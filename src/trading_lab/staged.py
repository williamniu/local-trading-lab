"""Reviewed 15-minute signal and paper-risk rules. No exchange calls or approval writes."""
import json
import math
import time
import uuid
from decimal import Decimal, ROUND_DOWN

FEE = .0002
STRESS = .0015


def risk_cost(amount, price, atr, spread_fraction=0., fixed_stop=None):
    values=(amount,price,atr,spread_fraction)
    if not all(math.isfinite(float(x)) for x in values) or min(amount,price,atr)<=0 or spread_fraction<0:
        raise ValueError("Finite positive position, price and ATR required")
    stop=price-min(2*atr,.03*price) if fixed_stop is None else float(fixed_stop)
    if not math.isfinite(stop) or stop<=0:raise ValueError("Finite positive fixed stop required")
    distance=max(0.,price-stop)
    # The ask already includes entry spread. Reserve exit spread and additional stress once.
    fees=amount*(price+stop)*FEE
    extra=amount*(price+stop)*STRESS
    exit_spread=amount*stop*spread_fraction
    return {"amount":amount,"price":price,"atr":atr,"stop_price":stop,
            "price_risk_usd":amount*distance,"native_roundtrip_fee_usd":fees,
            "additional_stress_reserve_usd":extra,"exit_spread_reserve_usd":exit_spread,
            "estimated_loss_usd":amount*distance+fees+extra+exit_spread,
            "fee_per_side":FEE,"additional_stress_per_side":STRESS,
            "spread_fraction":spread_fraction,"entry_spread_basis":"already in ask; not added twice"}


def sized_stake(price,atr,available=5000.,maximum=500.,spread_fraction=0.,step=None):
    if not all(math.isfinite(float(x)) and x>=0 for x in (available,maximum)):
        raise ValueError("Finite nonnegative cash/stake limits required")
    unit=risk_cost(1.,price,atr,spread_fraction)["estimated_loss_usd"]
    quantity=min(10/unit,500/(price*1.05),maximum/price,available/(price*(1+FEE)))
    if step is not None:
        step=Decimal(str(step))
        if not step.is_finite() or step<=0:raise ValueError("Positive amount step required")
        quantity=float((Decimal(str(quantity))/step).to_integral_value(rounding=ROUND_DOWN)*step)
    if quantity<=0:return 0.
    return quantity*price


def cooldown_end(final_fill):
    return math.ceil(final_fill/900)*900+4*900


def features(frame,params):
    """Attach only closed 15m information to the last constituent native 5m bar."""
    import numpy as np
    import pandas as pd
    import talib.abstract as ta
    source=frame.copy()
    if source.empty:return source
    source["date"]=pd.to_datetime(source.date,utc=True).dt.as_unit("ns")
    if source.date.duplicated().any() or not source.date.is_monotonic_increasing:
        raise ValueError("Native candles must be unique and ordered")
    stamps=source.date.astype('int64')//10**9
    if bool((stamps%300!=0).any()):raise ValueError("Native candle boundaries are not five minutes")
    a=source.assign(bucket=source.date.dt.floor('15min')).groupby('bucket',sort=True).agg(
        open=('open','first'),high=('high','max'),low=('low','min'),close=('close','last'),
        volume=('volume','sum'),count=('date','count'),first=('date','first'),last=('date','last')).reset_index()
    a['complete']=(a['count']==3)&(a['first']==a.bucket)&(a['last']==a.bucket+pd.Timedelta(minutes=10))
    a['valid_values']=np.isfinite(a[['open','high','low','close','volume']]).all(axis=1)&(a[['open','high','low','close']]>0).all(axis=1)&(a.volume>=0)
    a.loc[~a.valid_values,'complete']=False
    valid=a[a.complete].copy()
    segments=(valid.bucket.diff()!=pd.Timedelta(minutes=15)).cumsum()
    valid['ema_fast']=np.nan;valid['ema_slow']=np.nan;valid['atr']=np.nan;valid['relative_volume']=np.nan
    for _,part in valid.groupby(segments):
        i=part.index
        valid.loc[i,'ema_fast']=ta.EMA(part.close.to_numpy(),timeperiod=params.fast)
        valid.loc[i,'ema_slow']=ta.EMA(part.close.to_numpy(),timeperiod=params.slow)
        valid.loc[i,'atr']=ta.ATR(part[['high','low','close']],timeperiod=14)
        mean=part.volume.shift(1).rolling(20,min_periods=20).mean()
        valid.loc[i,'relative_volume']=part.volume/mean.where(mean>0)
    valid['trend_ok']=(valid.ema_fast>valid.ema_slow)
    valid['price_ok']=(valid.close>valid.open)&(valid.close>valid.ema_fast)
    valid['volume_ok']=(valid.relative_volume>=params.volume_ratio)
    valid['atr_ok']=(valid.atr/valid.close).between(.0015,.012,inclusive='both')
    valid['indicator_ok']=valid.ema_slow.notna()&valid.atr.notna()&(valid.atr>0)
    valid['market_ok']=valid.indicator_ok&valid.trend_ok&valid.price_ok
    if params.gates in ('volume','full'):valid['market_ok'] &= valid.volume_ok
    if params.gates=='full':valid['market_ok'] &= valid.atr_ok
    previous=valid.market_ok.shift(1,fill_value=True)
    consecutive=valid.bucket.diff()==pd.Timedelta(minutes=15)
    valid['pulse']=valid.market_ok&~previous&consecutive&valid.indicator_ok.shift(1,fill_value=False)
    valid['trend_exit']=valid.ema_fast<valid.ema_slow
    valid['signal_at']=valid.bucket.astype('int64')//10**9
    valid['available_at']=valid.bucket+pd.Timedelta(minutes=15)
    keep=['available_at','signal_at','ema_fast','ema_slow','atr','relative_volume','trend_ok','price_ok','volume_ok','atr_ok','indicator_ok','market_ok','pulse','trend_exit']
    source['available_at']=source.date+pd.Timedelta(minutes=5)
    out=pd.merge_asof(source,valid[keep].sort_values('available_at'),on='available_at',direction='backward')
    out['on_signal_close']=(out.available_at.astype('int64')//10**9==out.signal_at+900)
    for c in ('trend_ok','price_ok','volume_ok','atr_ok','indicator_ok','market_ok','pulse','trend_exit'):
        out[c]=out[c].eq(True)
    out['pulse'] &= out.on_signal_close
    out.attrs=frame.attrs.copy()
    return out.drop(columns='available_at')


def observe(store,version,pair,bar,market,pulse,now=None):
    now=time.time() if now is None else now
    key='staged:signal:'+str(version)+':'+pair
    blocked=store.entry_block(now)
    recovery=store.get('recovery',{})
    with store.transaction() as db:
        row=db.execute('SELECT value FROM kv WHERE key=?',(key,)).fetchone()
        old=json.loads(row[0]) if row else {}
        if old.get('bar')==bar:return old
        contiguous=old.get('bar')==bar-900 and old.get('epoch')==recovery.get('epoch')
        eligible=bool(contiguous and pulse and market and not old.get('market') and not blocked and
                      bar+900>=recovery.get('since',float('inf')) and 0<=now-(bar+900)<=420)
        value={'bar':bar,'market':bool(market),'epoch':recovery.get('epoch'),
               'status':'AVAILABLE' if eligible else 'SKIPPED','at':now,
               'reason':None if eligible else blocked or ('initial_or_recovery_baseline' if not contiguous else 'no_fresh_edge')}
        store.put(db,key,value)
        store.event_in(db,'STAGED_SIGNAL',dict(value,pair=pair,version=version))
        return value


def skip(store,version,pair,reason):
    key='staged:signal:'+str(version)+':'+pair
    with store.transaction() as db:
        row=db.execute('SELECT value FROM kv WHERE key=?',(key,)).fetchone()
        if row:
            value=json.loads(row[0]);value.update(status='SKIPPED',reason=reason)
            store.put(db,key,value)


def reserve_intent(store,config,pair,amount,rate,decision,db):
    """Called inside the order hard gate's transaction; cash/slots/intent commit together."""
    def get(key,default=None):
        row=db.execute('SELECT value FROM kv WHERE key=?',(key,)).fetchone()
        return json.loads(row[0]) if row else default
    account=get('account',{})
    if not account.get('reconciled') or not 0<=time.time()-account.get('at',0)<=90:
        raise PermissionError('Fresh account required for staged reservation')
    from .store import LOSS_FLOOR
    if account.get('equity',0)<=LOSS_FLOOR:raise PermissionError('Equity floor prevents entry')
    signal=get('staged:signal:'+str(config.get('lab_version'))+':'+pair,{})
    if signal.get('bar')!=decision.get('signal_at') or signal.get('status')!='DECIDED':
        raise PermissionError('Missing consumed staged signal')
    quote=store.quotes().get(pair,{})
    if not quote or not 0<=time.time()-quote.get('received_at',0)<=90 or quote['ask']<quote['bid']:
        raise PermissionError('Fresh native book required')
    spread=(quote['ask']-quote['bid'])/quote['ask']
    risk=risk_cost(amount,rate,decision['atr'],spread)
    if risk['estimated_loss_usd']>10+1e-8:raise PermissionError('Estimated stop and costs exceed USD10')
    reservations=get('staged:reservations',{})
    for identity,item in list(reservations.items()):
        row=db.execute('SELECT status,engine_order_id FROM order_intents WHERE id=?',(identity,)).fetchone()
        if row and row['status']=='RECONCILED' and row['engine_order_id'] in account.get('order_ids',[]) and account['at']>=item['at']:
            reservations.pop(identity)
    positions=account.get('positions',[])
    pending=[o for o in account.get('pending_orders',[]) if o.get('side')=='buy']
    pairs={p['pair'] for p in positions}|{o['ft_pair'] for o in pending}|{p['pair'] for p in reservations.values()}
    if pair in pairs or len(pairs)>=2:raise PermissionError('Staged position/duplicate-pair limit')
    pending_value=sum(max(0,float(o.get('amount') or o.get('ft_amount') or 0)-float(o.get('filled') or 0))*float(o.get('price') or o.get('ft_price') or 0)*1.05 for o in pending)
    reserved=sum(v['notional_buffered'] for v in reservations.values())
    exposure=sum(float(p['quantity'])*store.quotes()[p['pair']]['ask'] for p in positions)+pending_value+reserved
    cash=float(account.get('cash',0))-pending_value-reserved
    buffered=amount*rate*1.05
    if buffered>500+1e-8 or exposure+buffered>1000+1e-8 or buffered*(1+FEE)>cash+1e-8:
        raise PermissionError('Staged cash/exposure reservation exceeded')
    identity=uuid.uuid4().hex
    reservations[identity]={'pair':pair,'at':time.time(),'notional_buffered':buffered,'risk':risk,'version':config.get('lab_version')}
    store.put(db,'staged:reservations',reservations)
    db.execute("INSERT INTO order_intents(id,created,pair,side,status) VALUES (?,?,?,?,?)",(identity,time.time(),pair,'buy','STARTED'))
    decision.update(intent=identity,risk=risk)
    signal['status']='CONSUMED';signal['intent']=identity
    store.put(db,'staged:signal:'+str(config.get('lab_version'))+':'+pair,signal)
    return identity
