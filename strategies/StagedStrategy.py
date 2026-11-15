"""Reviewed v6.3.1. Signal timeframe 15m; execution retains native five-minute bars."""
from datetime import datetime, timezone
import math
import time

from freqtrade.strategy import IStrategy, CategoricalParameter, stoploss_from_absolute
from freqtrade.persistence import Trade
from trading_lab.models import Spec
from trading_lab.store import Store, PAIRS, INITIAL, LOSS_FLOOR
from trading_lab.staged import features, risk_cost, sized_stake, cooldown_end, observe, skip


class StagedStrategy(IStrategy):
    INTERFACE_VERSION = 3
    can_short = False
    timeframe = '5m'
    startup_candle_count = 1440
    process_only_new_candles = True
    minimal_roi = {}
    stoploss = -.03
    use_custom_stoploss = True
    trailing_stop = False
    position_adjustment_enable = False
    use_exit_signal = True
    exit_profit_only = False
    order_types = {'entry':'market','exit':'market','stoploss':'market','stoploss_on_exchange':False}
    order_time_in_force = {'entry':'GTC','exit':'GTC'}

    def __init__(self,config):
        super().__init__(config)
        self.spec=Spec.model_validate(config.get('lab_spec',{'template':'staged'}))
        if self.spec.template!='staged':raise ValueError('StagedStrategy requires its reviewed parameters')
        self._pending={};self._bt_loss=False;self._loop_time=None

    def _record(self,pair,current_time,stage,reason,**details):
        value={"pair":pair,"at":current_time.timestamp(),"stage":stage,"reason":reason,
               "params":self.spec.params.model_dump(),**details}
        if self.config.get('lab_runtime'):
            Store().event('STAGED_DECISION',value)
        elif self.config.get('lab_gate_trace'):
            from pathlib import Path
            from trading_lab.store import ROOT,canonical
            path=Path(self.config['lab_gate_trace']).resolve()
            if not path.is_relative_to((ROOT/'state').resolve()):raise PermissionError('Trace outside project state')
            with path.open('a') as out:out.write(canonical(value)+'\n')

    def populate_indicators(self,dataframe,metadata):
        if self.config.get('lab_runtime'):
            from trading_lab.data import live_quality
            Store().set('candle_health:'+metadata['pair'],live_quality(dataframe,lookback=self.startup_candle_count))
        return features(dataframe,self.spec.params)

    def populate_entry_trend(self,dataframe,metadata):
        dataframe['enter_long']=dataframe.pulse.astype(int)
        dataframe['enter_tag']='staged:'+self.spec.params.gates
        if self.config.get('lab_runtime') and not dataframe.empty:
            row=dataframe.iloc[-1]
            if not math.isfinite(float(row.signal_at)):
                dataframe['enter_long']=0
            else:
                state=observe(Store(),self.config.get('lab_version'),metadata['pair'],int(row.signal_at),bool(row.market_ok),bool(row.pulse))
                dataframe['enter_long']=0
                if state['status']=='AVAILABLE' and bool(row.pulse):
                    dataframe.loc[dataframe.index[-1],'enter_long']=1
        return dataframe

    def populate_exit_trend(self,dataframe,metadata):
        dataframe['exit_long']=0
        return dataframe

    def _row(self,pair,current_time):
        frame,_=self.dp.get_analyzed_dataframe(pair,self.timeframe)
        frame=frame[frame.date.astype('int64')//10**9+300<=current_time.timestamp()]
        if frame.empty:return None
        return frame.iloc[-1]

    def _cooling(self,pair,current_time):
        latest=0.
        for trade in Trade.get_trades_proxy(pair=pair,is_open=False):
            if trade.close_date_utc and trade.close_date_utc<=current_time:
                latest=max(latest,trade.close_date_utc.timestamp())
        if self.config.get('lab_runtime'):
            latest=max(latest,float(Store().get('staged:final_exit:'+pair,0)))
        return bool(latest and current_time.timestamp()<cooldown_end(latest))

    def _spread(self,pair):
        if not self.config.get('lab_runtime'):return 0.
        quote=Store().quotes().get(pair,{})
        if not quote or not 0<=time.time()-quote['received_at']<=90:raise ValueError('Fresh public book required')
        return (quote['ask']-quote['bid'])/quote['ask']

    def custom_stake_amount(self,pair,current_time,current_rate,proposed_stake,min_stake,max_stake,leverage,entry_tag,side,**kwargs):
        try:
            if side!='long' or leverage!=1 or self._bt_loss or self._cooling(pair,current_time):
                raise ValueError('Risk pause or cooldown')
            row=self._row(pair,current_time)
            if row is None or not bool(row.pulse):raise ValueError('No fresh closed signal')
            stake=sized_stake(current_rate,float(row.atr),available=max_stake,maximum=min(proposed_stake,max_stake),spread_fraction=self._spread(pair))
            if min_stake and stake<min_stake:raise ValueError('Rounded risk amount below native minimum')
            self._record(pair,current_time,'sizing','allowed',stake=stake,atr=float(row.atr))
            return stake
        except (ValueError,TypeError,KeyError) as exc:
            self._record(pair,current_time,'sizing','blocked',detail=str(exc))
            if self.config.get('lab_runtime'):skip(Store(),self.config.get('lab_version'),pair,'sizing_or_cooldown_block')
            return 0.

    def confirm_trade_entry(self,pair,order_type,amount,rate,time_in_force,current_time,entry_tag,side,**kwargs):
        row=self._row(pair,current_time)
        if (row is None or not bool(row.pulse) or side!='long' or self._bt_loss or
            self._cooling(pair,current_time) or amount*rate*1.05>500+1e-8 or
            risk_cost(amount,rate,float(row.atr),self._spread(pair))['estimated_loss_usd']>10+1e-8):
            if self.config.get('lab_runtime'):skip(Store(),self.config.get('lab_version'),pair,'entry_risk_block')
            return False
        if not self.config.get('lab_runtime'):
            opened=Trade.get_trades_proxy(is_open=True)
            exposure=0.
            for trade in opened:
                previous=self._row(trade.pair,current_time)
                if trade.pair==pair or previous is None:return False
                exposure+=float(trade.amount)*float(previous.close)
            if len(opened)>=2 or exposure+amount*rate*1.05>1000+1e-8:return False
        pending={'atr':float(row.atr),'signal_at':int(row.signal_at),'entry_rate':rate}
        if self.config.get('lab_runtime'):
            store=Store();blocked=store.entry_block()
            if blocked:
                skip(store,self.config.get('lab_version'),pair,blocked);return False
            key='staged:signal:'+str(self.config.get('lab_version'))+':'+pair
            with store.transaction() as db:
                raw=db.execute('SELECT value FROM kv WHERE key=?',(key,)).fetchone()
                import json
                state=json.loads(raw[0]) if raw else {}
                if state.get('status')!='AVAILABLE' or state.get('bar')!=pending['signal_at']:return False
                state['status']='DECIDED';store.put(db,key,state)
                store.put(db,'entry_check:'+pair,dict(pending,allowed=True,used=False,at=time.time(),
                    candle_at=row.date.timestamp(),version=self.config.get('lab_version'),amount=amount,rate=rate))
        self._pending[pair]=pending
        self._record(pair,current_time,'entry','confirmed',amount=amount,rate=rate,**pending)
        return True

    def check_entry_timeout(self,pair,trade,order,current_time,**kwargs):
        if self.config.get('lab_runtime') and Store().entry_block():return True
        if order.safe_filled>0:
            value=self._protection(trade,current_time)
            return not value or bool(value.get('error')) or current_time.timestamp()-value['first_fill_at']>=8*3600
        return False

    def _protection(self,trade,current_time):
        value=trade.get_custom_data('staged_v631')
        orders=[o for o in trade.orders if o.ft_order_side==trade.entry_side and o.safe_filled>0]
        if value:
            quantity=sum(o.safe_filled for o in orders)
            if value.get('checked_amount')!=quantity or value.get('checked_average')!=float(trade.open_rate):
                value=dict(value)
                risk=risk_cost(quantity,float(trade.open_rate),value['atr'],self._spread(trade.pair),fixed_stop=value['stop_price'])
                value.update(checked_amount=quantity,checked_average=float(trade.open_rate),
                    risk_overrun=bool(value.get('risk_overrun') or risk['estimated_loss_usd']>10+1e-6),filled_risk=risk)
                trade.set_custom_data('staged_v631',value)
            return value
        if not orders:return None
        dated=[o for o in orders if o.order_filled_utc is not None]
        if len(dated)!=len(orders):
            # No invented first-fill time for an open partial with insufficient native evidence.
            return {'error':'first_fill_unverified'}
        first=min(dated,key=lambda o:o.order_filled_utc)
        pending=self._pending.get(trade.pair)
        if self.config.get('lab_runtime'):
            pending=Store().get('entry_check:'+trade.pair,{})
        if not pending or 'atr' not in pending:return {'error':'entry_atr_unverified'}
        price=float(first.safe_price);atr=float(pending['atr'])
        value={'first_fill_at':first.order_filled_utc.timestamp(),'first_fill_basis':'native_order_fill',
               'entry_price':price,'atr':atr,'stop_price':price-min(2*atr,price*.03),
               'signal_at':pending['signal_at'],'risk_overrun':False}
        quantity=sum(o.safe_filled for o in orders)
        value['risk_overrun']=risk_cost(quantity,float(trade.open_rate),atr,self._spread(trade.pair),fixed_stop=value['stop_price'])['estimated_loss_usd']>10+1e-6
        value.update(checked_amount=quantity,checked_average=float(trade.open_rate))
        trade.set_custom_data('staged_v631',value)
        return value

    def order_filled(self,pair,trade,order,current_time,**kwargs):
        if order.ft_order_side==trade.entry_side:
            self._protection(trade,current_time)
        elif not trade.is_open and order.safe_filled>0:
            stamp=order.order_filled_utc
            if stamp is not None:
                trade.set_custom_data('staged_final_exit_at',stamp.timestamp())
                if self.config.get('lab_runtime'):Store().set('staged:final_exit:'+pair,stamp.timestamp())

    def custom_stoploss(self,pair,trade,current_time,current_rate,current_profit,after_fill,**kwargs):
        value=self._protection(trade,current_time)
        if not value or value.get('error'):return None
        stop=max(value['stop_price'],float(trade.stop_loss or 0))
        return stoploss_from_absolute(stop,current_rate,is_short=False,leverage=1)

    def custom_exit(self,pair,trade,current_time,current_rate,current_profit,**kwargs):
        value=self._protection(trade,current_time)
        reasons=[]
        if self.config.get('lab_runtime'):
            if Store().get('liquidate'):reasons.append('risk_liquidation')
        elif self._bt_loss:reasons.append('risk_liquidation')
        if value and value.get('error'):reasons.append('protection_unverified')
        elif value:
            if value.get('risk_overrun'):reasons.append('entry_risk_overrun')
            if current_rate<=value['stop_price']:reasons.append('initial_stop')
            if current_time.timestamp()-value['first_fill_at']>=8*3600:reasons.append('time_exit_8h')
        row=self._row(pair,current_time)
        if row is not None and bool(row.trend_exit):reasons.append('trend_exit')
        if reasons:
            trade.set_custom_data('staged_exit_triggers',{'at':current_time.timestamp(),'reasons':reasons})
            self._record(pair,current_time,'exit',reasons[0],all_triggers=reasons)
            return reasons[0]
        return None

    def bot_loop_start(self,current_time,**kwargs):
        if self._loop_time and current_time<self._loop_time:
            self._bt_loss=False;self._pending={}
        self._loop_time=current_time
        trades=Trade.get_trades_proxy()
        if self.config.get('lab_runtime'):
            failures=[]
            for t in trades:
                if t.is_open and t.amount>0:
                    value=self._protection(t,current_time)
                    if not value or value.get('error'):failures.append({'pair':t.pair,'trade':t.id,'reason':value})
            store=Store()
            if failures:store.set('staged:protection_hold',failures)
            elif store.get('account',{}).get('reconciled') and not store.get('unresolved_intents'):
                store.set('staged:protection_hold',[])
            return
        equity=INITIAL
        for t in trades:
            if not t.is_open:
                equity+=float(t.close_profit_abs or 0)
            elif t.amount>0:
                row=self._row(t.pair,current_time)
                if row is not None:
                    mark=float(row.close)
                    equity+=t.amount*(mark-t.open_rate)-t.amount*(mark+t.open_rate)*.0002
        if equity<=LOSS_FLOOR:self._bt_loss=True


class OptimizableStaged(StagedStrategy):
    buy_fast=CategoricalParameter([12,20,32],default=20,space='buy')
    buy_slow=CategoricalParameter([60,80,120],default=80,space='buy')
    buy_volume=CategoricalParameter([1.2,1.5,1.8],default=1.5,space='buy')

    def populate_indicators(self,dataframe,metadata):
        self.spec.params.fast=int(self.buy_fast.value)
        self.spec.params.slow=int(self.buy_slow.value)
        self.spec.params.volume_ratio=float(self.buy_volume.value)
        return super().populate_indicators(dataframe,metadata)
