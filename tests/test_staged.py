import hashlib
from pathlib import Path
import json
import pandas as pd
import pytest
from trading_lab import data
from trading_lab.store import canonical, digest


@pytest.fixture
def registered_segment(tmp_path,monkeypatch):
    monkeypatch.setattr(data,'ROOT',tmp_path)
    start,end=1777334400,1788134400
    folder=tmp_path/'data';folder.mkdir()
    rules=folder/'rules.json';rules.write_text('{}')
    manifest={'source':'Binance.US public REST','exchange':'binanceus','timeframe':'5m',
        'identity_schema':'venue-v1','data_id':'a'*64,'pairs':{},
        'market_rules':{'file':'data/rules.json','sha256':hashlib.sha256(rules.read_bytes()).hexdigest()}}
    for pair in ('BTC/USDT','ETH/USDT'):
        frame=pd.DataFrame({'date':pd.to_datetime(range(start,end,300),unit='s',utc=True),
            'open':100.,'high':101.,'low':99.,'close':100.,'volume':1.})
        path=folder/(pair[:3]+'.feather');frame.to_feather(path)
        manifest['pairs'][pair]={'source_file':str(path.relative_to(tmp_path)),
            'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'raw':[]}
    original=data.load_manifest
    monkeypatch.setattr(data,'load_manifest',lambda identity:manifest if identity=='a'*64 else original(identity))
    pointer=folder/'latest-binanceus.json';pointer.write_text('current source preserved')
    plan={'approval_plan':'LTL-001 v6.3.1','source_data_id':'a'*64,'window':[start,end]};plan['id']=digest(plan)
    return plan,manifest,pointer


def test_registered125_segment_preserves_live_pointer_and_validates_every_bar(registered_segment):
    plan,source,pointer=registered_segment
    result=data.select_registered_segment(plan)
    assert result['end']-result['start']==125*86400
    assert all(v['quality']['ok'] and v['quality']['rows']==36000 for v in result['pairs'].values())
    assert pointer.read_text()=='current source preserved'
    assert data.select_registered_segment(plan)==result
    frame_path=data.ROOT/result['pairs']['BTC/USDT']['file'];frame_path.write_bytes(b'tampered')
    with pytest.raises(ValueError):data.select_registered_segment(plan)


def test_segment_cannot_silently_change_dates_or_fill_gap(registered_segment):
    plan,source,pointer=registered_segment
    wrong={**plan,'window':[plan['window'][0]+300,plan['window'][1]]};wrong['id']=digest({k:v for k,v in wrong.items() if k!='id'})
    with pytest.raises(PermissionError):data.select_registered_segment(wrong)
    row=source['pairs']['BTC/USDT'];path=data.ROOT/row['source_file']
    frame=pd.read_feather(path).drop(100).reset_index(drop=True);frame.to_feather(path)
    row['source_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(ValueError,match='incomplete'):data.select_registered_segment(plan)
    assert pointer.read_text()=='current source preserved'

from trading_lab.models import Spec
from trading_lab import staged, engine
import importlib.util
import numpy as np
import time
from datetime import datetime,timezone
from types import SimpleNamespace


def native_frame(n=1800):
    x=np.arange(n,dtype=float)
    close=100+x*.01+np.sin(x/11)*.3
    return pd.DataFrame({'date':pd.date_range('2026-01-01',periods=n,freq='5min',tz='UTC'),
        'open':close-.02,'high':close+.2,'low':close-.2,'close':close,'volume':1.+(x%30==29)*15})


def strategy(config=None):
    path=engine.STRATEGY.with_name('StagedStrategy.py')
    spec=importlib.util.spec_from_file_location('staged_test',path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod.StagedStrategy(config or engine.paper_config({'template':'staged'}))


def test_15m_features_never_use_unclosed_or_future_bars():
    raw=native_frame();params=Spec.model_validate({'template':'staged'}).params
    full=staged.features(raw,params)
    for length in (1000,1001,1002):
        prefix=staged.features(raw.iloc[:length].copy(),params)
        pd.testing.assert_frame_equal(prefix,full.iloc[:length].reset_index(drop=True))
    assert not full.loc[(full.date.dt.minute%15)!=10,'pulse'].any()
    known=full[full.signal_at.notna()]
    assert (known.date.astype('int64')//10**9+300>=known.signal_at+900).all()


def test_previous20_volume_excludes_current_and_partial_groups():
    params=Spec.model_validate({'template':'staged'}).params
    raw=native_frame();out=staged.features(raw,params)
    index=raw.index[-1];groups=raw.groupby(raw.date.dt.floor('15min')).volume.sum()
    expected=groups.iloc[-1]/groups.iloc[-21:-1].mean()
    assert out.iloc[-1].relative_volume==pytest.approx(expected)
    broken=raw.drop(len(raw)-2).reset_index(drop=True)
    assert not staged.features(broken,params).iloc[-1].pulse
    duplicate=pd.concat([raw,raw.tail(1)])
    with pytest.raises(ValueError):staged.features(duplicate,params)


def test_costs_and_native_rounding_cannot_exceed_ten_dollars():
    stake=staged.sized_stake(100.,1.,step=.001,spread_fraction=.001)
    risk=staged.risk_cost(stake/100,100.,1.,.001)
    assert risk['estimated_loss_usd']<=10 and stake<500
    assert risk['native_roundtrip_fee_usd']==pytest.approx(stake/100*(100+98)*.0002)
    assert risk['additional_stress_reserve_usd']==pytest.approx(stake/100*(100+98)*.0015)
    assert staged.risk_cost(1,100,20)['stop_price']==97
    for value in (float('nan'),float('inf'),-1):
        with pytest.raises(ValueError):staged.risk_cost(1,100,value)


def test_four_complete_period_cooldown_has_no_boundary_reset():
    at=datetime(2026,1,1,10,7,tzinfo=timezone.utc).timestamp()
    assert datetime.fromtimestamp(staged.cooldown_end(at),timezone.utc).strftime('%H:%M')=='11:15'
    exact=datetime(2026,1,1,10,0,tzinfo=timezone.utc).timestamp()
    assert staged.cooldown_end(exact)==exact+3600


def test_signal_block_is_consumed_and_restart_does_not_create_edge(tmp_path,monkeypatch):
    from trading_lab.store import Store
    store=Store(tmp_path/'control.sqlite');now=1800000000.;bar=now//900*900-900
    store.set('recovery',{'epoch':'a','since':now-3600})
    monkeypatch.setattr(store,'entry_block',lambda now=None:None)
    assert staged.observe(store,'v','BTC/USDT',bar-900,False,False,now-900)['status']=='SKIPPED'
    monkeypatch.setattr(store,'entry_block',lambda now=None:'cash_block')
    assert staged.observe(store,'v','BTC/USDT',bar,True,True,now)['status']=='SKIPPED'
    monkeypatch.setattr(store,'entry_block',lambda now=None:None)
    assert staged.observe(store,'v','BTC/USDT',bar,True,True,now+1)['status']=='SKIPPED'
    assert staged.observe(store,'v','BTC/USDT',bar+900,True,False,now+900)['status']=='SKIPPED'
    staged.observe(store,'v','BTC/USDT',bar+1800,False,False,now+1800)
    assert staged.observe(store,'v','BTC/USDT',bar+2700,True,True,now+2700)['status']=='AVAILABLE'
    store.set('recovery',{'epoch':'b','since':now+2701})
    assert staged.observe(store,'v','BTC/USDT',bar+3600,True,True,now+3600)['status']=='SKIPPED'


def test_native_hyperopt_values_actually_recalculate_indicators():
    st=strategy();raw=native_frame()
    a=st.populate_indicators(raw,{'pair':'BTC/USDT'})
    st.spec.params.fast=32;st.spec.params.slow=120;st.spec.params.volume_ratio=1.8
    b=st.populate_indicators(raw,{'pair':'BTC/USDT'})
    assert a.ema_fast.iloc[-1]!=b.ema_fast.iloc[-1] and a.ema_slow.iloc[-1]!=b.ema_slow.iloc[-1]
    assert st.minimal_roi=={} and st.trailing_stop is False
    assert st.spec.params.gates=='full'


def test_partial_fill_timestamp_fixed_stop_and_exit_order():
    st=strategy();now=datetime(2026,1,2,tzinfo=timezone.utc)
    first=now.timestamp()-8*3600
    class TradeFixture:
        pair='BTC/USDT';entry_side='buy';open_rate=100.;amount=1.;stop_loss=97.;is_open=True
        orders=[SimpleNamespace(ft_order_side='buy',safe_filled=1.,order_filled_utc=datetime.fromtimestamp(first,timezone.utc),safe_price=100.)]
        def __init__(self):self.meta={}
        def get_custom_data(self,k):return self.meta.get(k)
        def set_custom_data(self,k,v):self.meta[k]=v
    t=TradeFixture();st._pending['BTC/USDT']={'atr':1.,'signal_at':first-900}
    st._row=lambda *a:SimpleNamespace(trend_exit=True)
    value=st._protection(t,now);assert value['first_fill_at']==first and value['stop_price']==98
    st._pending['BTC/USDT']['atr']=20.
    assert st._protection(t,now)==value
    assert st.custom_exit('BTC/USDT',t,now,100.,0)=='time_exit_8h'
    assert st.custom_exit('BTC/USDT',t,now,97.,0)=='initial_stop'
    t.orders[0].order_filled_utc=None;t.meta={}
    assert st.custom_exit('BTC/USDT',t,now,100.,0)=='protection_unverified'


def test_atomic_reservation_counts_inflight_cash_and_blocks_duplicate(tmp_path,monkeypatch):
    from trading_lab.store import Store
    from concurrent.futures import ThreadPoolExecutor
    store=Store(tmp_path/'control.sqlite');now=time.time()
    store.set('account',{'at':now,'reconciled':True,'equity':5000.,'cash':500.,'positions':[],
        'pending_orders':[],'order_ids':[]})
    store.set('recovery',{'status':'READY'})
    for pair in ('BTC/USDT','ETH/USDT'):
        store.update_quote(pair,100.,99.99,100.,now)
        store.set('staged:signal:v:'+pair,{'bar':int(now//900)*900-900,'status':'DECIDED'})
    config={'lab_version':'v'}
    def submit(pair):
        try:
            with store.transaction() as db:
                decision={'atr':.5,'signal_at':int(now//900)*900-900}
                return staged.reserve_intent(store,config,pair,4.5,100.,decision,db)
        except PermissionError:return None
    with ThreadPoolExecutor(2) as pool:ids=list(pool.map(submit,('BTC/USDT','ETH/USDT')))
    assert sum(x is not None for x in ids)==1
    assert len(store.get('staged:reservations'))==1
    assert len(store.rows('SELECT * FROM order_intents'))==1
    assert not store.rows('SELECT * FROM approvals')
    reserved=next(iter(store.get('staged:reservations').values()))
    assert submit(reserved['pair']) is None


def test_risk_inputs_reject_nonfinite_cash_limits():
    with pytest.raises(ValueError):staged.sized_stake(100,1,available=float('nan'))
    assert staged.sized_stake(100,1,available=0)==0


def test_staged_persistent_study_defers_without_reset_or_approval(tmp_path,monkeypatch):
    from trading_lab import staged_research as sr
    from trading_lab.store import Store
    monkeypatch.setattr(sr,'ROOT',tmp_path);(tmp_path/'reports').mkdir()
    baseline=Spec.model_validate({'template':'staged'}).model_dump()
    plan={'baseline':baseline,'data_id':'c'*64,'protocol_id':'p','strategy_hash':engine.code_hash(baseline),
          'support_hashes':engine.support_hashes(),'research_source_sha256':hashlib.sha256(Path(sr.__file__).read_bytes()).hexdigest(),'ablations':['trend','volume','full']}
    plan['id']=digest(plan);folder=tmp_path/'state/studies/staged'/plan['id'];folder.mkdir(parents=True)
    path=folder/'plan.json';path.write_text(canonical(plan));before=path.read_bytes()
    monkeypatch.setattr(sr,'load_manifest',lambda identity:{'data_id':identity})
    monkeypatch.setattr(sr,'protocol',lambda *a:{'protocol_id':'p'})
    store=Store(tmp_path/'control');assert store.reserve_budget(20)
    result=sr.run(store,plan['id'])
    assert result['status']=='WAITING_BUDGET' and result['phase']=='ablation:trend'
    assert Store(tmp_path/'control').rows('SELECT used FROM budgets')==[{'used':20}]
    assert path.read_bytes()==before and not store.rows('SELECT * FROM approvals')
    assert store.get('active_version') is None
    plan['support_hashes']={};plan['id']=digest({k:v for k,v in plan.items() if k!='id'});path.write_text(canonical(plan))
    with pytest.raises(ValueError,match='source/plan'):sr.run(store,folder.name)


def test_staged_review_package_needs_specific_approval_and_rejects_support_tamper(tmp_path,monkeypatch):
    import zipfile
    from trading_lab import versions,costs
    from trading_lab.store import Store
    monkeypatch.setattr(versions,'ROOT',tmp_path);monkeypatch.setattr(costs,'ROOT',tmp_path)
    store=Store(tmp_path/'control');spec=Spec.model_validate({'template':'staged'}).model_dump()
    source=engine.strategy_source(spec).read_bytes();code=hashlib.sha256(source).hexdigest();data_id='e'*64
    manifest={'data_id':data_id,'source':'Binance.US public REST','exchange':'binanceus','timeframe':'5m','pairs':{'BTC/USDT':{},'ETH/USDT':{}}}
    protocol={'data_id':data_id,'code_hash':code,'fee_per_side':.0002};protocol['protocol_id']=digest(protocol)
    for name,value in [('data/manifests/'+data_id+'.json',manifest),('state/protocols/'+versions.staged_protocol_name(data_id,code,engine.support_hashes()),protocol)]:
        path=tmp_path/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(canonical(value))
    monkeypatch.setattr(data,'load_manifest',lambda identity:manifest)
    raw={'trades':[{'is_open':False,'is_short':False,'leverage':1,'pair':'BTC/USDT','exit_reason':'trend_exit',
        'amount':1.,'open_rate':100.,'close_rate':90.,'fee_open':.0002,'fee_close':.0002,'stake_amount':100.,
        'profit_abs':-10.038,'open_timestamp':1,'close_timestamp':2}],'profit_total_abs':-10.038}
    artifact=tmp_path/'state/test-native.zip';artifact.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(artifact,'w') as z:z.writestr('StagedStrategy.py',source);z.writestr('native.json',canonical({'strategy':{'StagedStrategy':raw}}))
    fold={'artifact':'state/test-native.zip','artifact_sha256':hashlib.sha256(artifact.read_bytes()).hexdigest(),'code_hash':code,
        'metrics':{'start':0,'end':3,'trade_count':1,'engine_profit_usd':-10.038,'turnover_usd':190.,'net_after_execution_stress_usd':-10.323,'max_drawdown':.01}}
    report={'status':'REJECTED','folds':[fold]*4,'sealed_test_opened':False,'reason':'Explicit isolated native-format fixture','validation_net_usd':-30.969}
    original=versions.register(spec,'REJECTED',report,data_id,protocol['protocol_id'],store)
    candidate=versions.register_experimental(original,store)
    assert versions.verify(candidate,store)[0]['status']=='EXPERIMENTAL_PAPER_PENDING'
    assert not store.rows('SELECT * FROM approvals') and store.get('active_version') is None
    with pytest.raises(PermissionError):versions.verify(candidate,store,approved=True)
    target=versions.version_path(candidate)/'support/src/trading_lab/staged.py';target.chmod(0o600);target.write_text('tampered')
    with pytest.raises(ValueError):versions.decide(candidate,'approve_experimental',store)
    assert not store.rows('SELECT * FROM approvals')
