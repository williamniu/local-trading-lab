import copy
import hashlib
import json
import time
from urllib.parse import parse_qs, urlsplit

import pandas as pd
import pytest

from trading_lab import data, engine, net, versions
from trading_lab.store import canonical, digest


@pytest.mark.parametrize('path',[
    'https://api.binance.com/api/v3/klines?symbol=BTCUSD&interval=5m',
    'https://api.binance.us/api/v3/account',
    'https://api.binance.us/api/v3/order',
    'https://api.binance.us/api/v3/order/test',
    'https://api.binance.us/sapi/v1/capital/config/getall',
    'https://api.binance.us/api/v3/time?signature=abc',
    'https://api.binance.us/api/v3/time?apiKey=abc',
    'https://api.binance.us/api/v3/klines?symbol=LUNAUSDT&interval=5m',
    'https://api.binance.us/api/v3/klines?symbol=USDTUSD&interval=15m',
    'https://api.binance.us/api/v3/klines?symbol=SOLUSDT&interval=4h',
    'https://api.binance.us/api/v3/klines?symbol=BTCUSDC&interval=15m',
    'https://api.binance.us/api/v3/klines?symbol=BTCUSDT&interval=1h',
    'https://api.binance.us/api/v3/klines?symbol=BTCUSDT&interval=1m',
    'https://api.binance.us/api/v3/klines?symbol=BTCUSD&symbol=ETHUSD&interval=5m',
    'https://api.binance.us/api/v3/ticker/bookTicker?symbols=%5B%22BTCUSDT%22%2C%22FAKEUSDT%22%5D',
    'https://api.binance.us/api/v3/time#credentials',
    'https://api.binance.us.evil.example/api/v3/time',
])
def test_binance_private_international_and_unreviewed_queries_refused(path):
    with pytest.raises(PermissionError):net.validate_public_request(path)


def test_public_gets_allowed_without_credentials_only():
    for path in ['/api/v3/time','/api/v3/exchangeInfo?permissions=SPOT',
                 '/api/v3/klines?symbol=BTCUSD&interval=5m&limit=1000',
                 '/api/v3/depth?symbol=ETHUSD&limit=1000']:
        net.validate_public_request('https://api.binance.us'+path)
    for headers in [{'X-MBX-APIKEY':'test'},{'Authorization':'test'}]:
        with pytest.raises(PermissionError):net.validate_public_request('https://api.binance.us/api/v3/time',headers=headers)
    with pytest.raises(PermissionError):net.validate_public_request('https://api.binance.us/api/v3/time','POST')


@pytest.mark.parametrize('change',[
    {'fee':0}, {'fee':.02}, {'fee':.006}, {'dry_run':False},
    {'exchange':{'name':'binance'}}, {'lab_execution':net.execution_context(exchange='coinbaseexchange')},
])
def test_venue_fee_and_live_tampering_rejected(change):
    config=engine.paper_config();config.update(copy.deepcopy(change))
    with pytest.raises((PermissionError,ValueError)):engine.validate_paper_config(config)


def test_market_config_and_legacy_context_remain_distinct():
    now=engine.paper_config();engine.validate_paper_config(now)
    assert now['fee']==.0002 and now['lab_execution']['fee_role']=='taker'
    assert now['exchange']['name']=='binanceus' and now['order_types']['entry']=='market'
    assert now['dry_run_wallet']==5000 and now['stake_amount']==500
    old=engine.paper_config(exchange='coinbaseexchange');engine.validate_paper_config(old)
    old['lab_runtime']=True
    with pytest.raises(PermissionError,match='Legacy'):engine.validate_paper_config(old)
    assert versions.version_execution({})==net.execution_context(exchange='coinbaseexchange')


def test_native_quote_failure_never_becomes_a_fresh_quote(monkeypatch):
    stamp=time.time()
    rows=[{'symbol':s,'bidPrice':'99','askPrice':'101','bidQty':'1','askQty':'1'} for s in net.SYMBOLS.values()]
    server={'serverTime':int(stamp*1000)}
    monkeypatch.setattr(net,'public_get',lambda path,**kw:(server,b'{}') if path=='/api/v3/time' else (rows,b'{}'))
    assert set(net.public_quotes())=={'BTC/USDT','ETH/USDT'}
    rows[0]['bidQty']='0'
    with pytest.raises(ValueError):net.public_quotes()
    rows[0]['bidQty']='1';server['serverTime']=int((stamp-60)*1000)
    with pytest.raises(ValueError):net.public_quotes()


def test_zero_volume_candles_require_matching_native_evidence(monkeypatch):
    now=int(time.time()//300)*300+1
    stamps=list(range(now//300*300-240*300,now//300*300,300))
    frame=pd.DataFrame({'date':pd.to_datetime(stamps,unit='s',utc=True),
                        'open':100.,'high':101.,'low':99.,'close':100.,'volume':0.})
    frame.attrs['lab_pair']='BTC/USDT'
    native=[[t*1000,'100','101','99','100','0',(t+300)*1000-1,'0',0,'0','0','0'] for t in stamps]
    raw=canonical(native).encode()
    monkeypatch.setattr(data,'public_get',lambda *a,**k:(native,raw))
    assert data.live_quality(frame,now)['ok']
    assert data.live_quality(frame,now)['native_zero_volume_verified']
    native.pop()
    assert not data.live_quality(frame,now)['ok']
    frame.attrs.clear()
    assert not data.live_quality(frame,now)['ok']


def test_binance_ingestion_keeps_legacy_pointer_and_rejects_venue_relabelling(tmp_path,monkeypatch):
    monkeypatch.setattr(data,'ROOT',tmp_path);monkeypatch.setattr(data,'prepare',lambda:None)
    monkeypatch.setattr(data.time,'sleep',lambda _:None)
    (tmp_path/'data/manifests').mkdir(parents=True)
    old=tmp_path/'data/latest.json';old.write_text('ORIGINAL COINBASE POINTER')
    end=1704672000  # UTC day boundary
    assert end%86400==0
    def get(path,**kwargs):
        if path.startswith('/api/v3/exchangeInfo'):
            value={'symbols':[{'symbol':s,'status':'TRADING','isSpotTradingAllowed':True} for s in net.SYMBOLS.values()]}
        else:
            q=parse_qs(urlsplit(path).query);a=int(q['startTime'][0]);b=int(q['endTime'][0])
            value=[[t,'100','101','99','100','0',t+299999,'0',0,'0','0','0'] for t in range(a,b+1,300000)]
        return value,canonical(value).encode()
    monkeypatch.setattr(data,'public_get',get)
    manifest=data.download_history(7,end=end)
    assert old.read_text()=='ORIGINAL COINBASE POINTER'
    assert manifest['exchange']=='binanceus' and all(r['quality']['ok'] for r in manifest['pairs'].values())
    assert data.load_manifest()['data_id']==manifest['data_id']
    assert net.execution_context(manifest)['fee_per_side']==.0002
    pointer=tmp_path/'data/latest-binanceus.json'
    manifest['source']='Coinbase Exchange public REST';pointer.write_text(canonical(manifest))
    with pytest.raises(ValueError):data.load_manifest()


def test_new_version_cannot_change_native_protocol_fee(tmp_path,monkeypatch):
    monkeypatch.setattr(versions,'ROOT',tmp_path)
    identity='1'*64
    manifest={'data_id':identity,'exchange':'binanceus','source':'Binance.US public REST',
              'timeframe':'5m','pairs':{'BTC/USDT':{},'ETH/USDT':{}}}
    protocol={'data_id':identity,'fee_per_side':.0002}
    protocol['protocol_id']=digest(protocol)
    for name,value in [('data/manifests/'+identity+'.json',manifest),('state/protocols/'+identity+'.json',protocol)]:
        path=tmp_path/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(canonical(value))
    body={'execution':net.execution_context(),'data_id':identity,'protocol_id':protocol['protocol_id']}
    assert versions.version_execution(body)==net.execution_context()
    protocol['fee_per_side']=.006
    (tmp_path/'state/protocols'/(identity+'.json')).write_text(canonical(protocol))
    with pytest.raises(PermissionError):versions.version_execution(body)


@pytest.mark.parametrize("days,expected",[(54,"WAITING_DATA"),(90,"WAITING_BUDGET")])
def test_durable_control_waits_without_changing_budget_or_qualification(tmp_path,monkeypatch,days,expected):
    from trading_lab import research
    from trading_lab.store import Store
    monkeypatch.setattr(research,"ROOT",tmp_path)
    (tmp_path/"reports").mkdir()
    store=Store(tmp_path/"control.sqlite");assert store.reserve_budget(19)
    registered=research.register_venue_study(store)
    assert research.register_venue_study(store)==registered
    m={"exchange":"binanceus","source":"Binance.US public REST","timeframe":"5m",
       "pairs":{"BTC/USDT":{},"ETH/USDT":{}},"data_id":"a"*64,"start":0,"end":days*86400}
    monkeypatch.setattr(research,"load_manifest",lambda *args:m)
    result=research.run_venue_study(store,registered["study_id"])
    assert result["status"]==expected and result["specific_version"] is None
    assert store.rows("SELECT used FROM budgets")==[{"used":19}]
    assert not store.rows("SELECT * FROM experiments") and not store.rows("SELECT * FROM approvals")
    assert len(store.rows("SELECT * FROM jobs"))==1
    assert (tmp_path/"state/studies/binanceus/plan.json").stat().st_mode&0o222==0


@pytest.mark.parametrize("identity",[None,""])
def test_explicit_exchange_identity_cannot_fall_back_to_default(identity):
    config=engine.paper_config();config["exchange"]["name"]=identity
    with pytest.raises(PermissionError):engine.validate_paper_config(config)


def test_protocol_cache_cannot_bind_foreign_data_even_with_a_valid_self_hash(tmp_path,monkeypatch):
    from trading_lab import research
    monkeypatch.setattr(research,"ROOT",tmp_path)
    m={"exchange":"binanceus","source":"Binance.US public REST","timeframe":"5m",
       "pairs":{"BTC/USD":{},"ETH/USD":{}},"data_id":"a"*64,"start":0,"end":90*86400}
    p=research.protocol(m);p["data_id"]="b"*64;p.pop("protocol_id");p["protocol_id"]=digest(p)
    (tmp_path/"state/protocols"/(m["data_id"]+".json")).write_text(canonical(p))
    with pytest.raises(ValueError):research.protocol(m)


def test_engineering_probe_cannot_consume_a_tampered_registration(tmp_path,monkeypatch):
    from trading_lab import research
    from trading_lab.store import Store
    monkeypatch.setattr(research,"ROOT",tmp_path)
    store=Store(tmp_path/"control.sqlite");registered=research.register_venue_study(store)
    path=tmp_path/registered["plan"];plan=json.loads(path.read_text())
    payload={"engineering_only":True,"execution":net.execution_context(),"code_hash":research.code_hash(),"spec":plan["spec"]}
    plan["data_selection"]="changed after registration";path.chmod(0o600);path.write_text(canonical(plan))
    with pytest.raises(PermissionError):research.venue_engineering_backtest(store,payload)
    assert not store.rows("SELECT * FROM budgets")


@pytest.mark.parametrize('path',[
    '/api/v3/klines?symbol=BTCUSDT&interval=15m&limit=1000',
    '/api/v3/klines?symbol=ETHUSDT&interval=5m',
    '/api/v3/klines?symbol=SOLUSDT&interval=15m',
    '/api/v3/klines?symbol=MATICUSDT&interval=1d&startTime=0&limit=1000',
    '/api/v3/exchangeInfo',
    '/api/v3/klines?symbol=BTCUSD&interval=15m',
    '/api/v3/ticker/bookTicker?symbols=%5B%22BTCUSDT%22%2C%22ETHUSDT%22%5D',
])
def test_card46_research_symbols_and_intervals_allowed(path):
    net.validate_public_request('https://api.binance.us'+path)


def test_card46_current_context_is_usdt_and_legacy_usd_context_is_unchanged():
    current=net.execution_context()
    assert current['quote_currency']=='USDT' and current['pairs']==['BTC/USDT','ETH/USDT']
    legacy={'exchange':'binanceus','source':'Binance.US public REST','timeframe':'5m','pairs':{'BTC/USD':{},'ETH/USD':{}}}
    # Same dict as before card 46, so historical data identities stay valid.
    assert net.execution_context(legacy)=={'exchange':'binanceus','source':'Binance.US public REST','quote_currency':'USD',
        'pairs':['BTC/USD','ETH/USD'],'timeframe':'5m','fee_per_side':.0002,'order_type':'market','fee_role':'taker',
        'extra_stress_per_side':.0015}
    with pytest.raises(ValueError):
        net.execution_context({'exchange':'coinbaseexchange','source':'Coinbase Exchange public REST','timeframe':'5m',
                               'pairs':{'BTC/USDT':{},'ETH/USDT':{}}})
    with pytest.raises(ValueError):
        net.execution_context({**legacy,'pairs':{'BTC/USDT':{},'ETH/USD':{}}})


def test_card46_runtime_config_is_usdt_and_rejects_usd_whitelist():
    config=engine.paper_config({})
    assert config['stake_currency']=='USDT' and config['exchange']['pair_whitelist']==['BTC/USDT','ETH/USDT']
    engine.validate_paper_config(config)
    bad=json.loads(json.dumps(config));bad['exchange']['pair_whitelist']=['BTC/USD','ETH/USD']
    with pytest.raises(PermissionError):engine.validate_paper_config(bad)
    bad=json.loads(json.dumps(config));bad['stake_currency']='USD'
    with pytest.raises(PermissionError):engine.validate_paper_config(bad)
