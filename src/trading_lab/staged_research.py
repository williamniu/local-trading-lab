"""One preregistered v6.3.1 campaign, using the existing worker and shared budget."""
import hashlib
import json
import math
import time
import uuid
from pathlib import Path

from .store import ROOT,Store,canonical,digest,utc
from .models import Spec
from .data import load_manifest,load_frame
from .engine import backtest,paper_config,run_engine,code_hash,strategy_source,support_hashes
from .research import protocol,evaluate,_study_snapshot
from .evaluation import summarize
from . import versions,costs


def register(store=None):
    store=store or Store()
    control=json.loads((ROOT/'reports/card39-control.json').read_text())
    if control['status']!='DONE' or not control.get('specific_version'):
        raise ValueError('Original four-window control and immutable review package must finish first')
    versions.verify(control['specific_version'],store)
    baseline=Spec.model_validate({'template':'staged'}).model_dump()
    m=load_manifest(control['data_id']);p=protocol(m,baseline)
    current=ROOT/'state/studies/staged/current.json'
    if current.exists():
        previous=json.loads(current.read_text())
        plan=json.loads((ROOT/'state/studies/staged'/previous['study_id']/'plan.json').read_text())
        if plan['strategy_hash']==code_hash(baseline) and plan['support_hashes']==support_hashes() and plan['research_source_sha256']==hashlib.sha256(Path(__file__).read_bytes()).hexdigest():
            return previous
    plan={'at':utc(),'approval_plan':'LTL-001 v6.3.1','data_id':m['data_id'],
          'protocol_id':p['protocol_id'],'strategy_hash':code_hash(baseline),'support_hashes':support_hashes(),
          'research_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'baseline':baseline,'ablations':['trend','volume','full'],'training_epochs':5,'training_cap':20,
          'candidate_space':{'fast':[12,20,32],'slow':[60,80,120],'volume_ratio':[1.2,1.5,1.8]},
          'seed':1729,'selection':'Train-only native loss among positive post-stress candidates; otherwise fixed baseline diagnostic, no promotion',
          'budget':'Shared 20 units per UTC day; 1..5 epochs in this job; no resets',
          'control_package':control['specific_version'],'activation':'Only explicit human approval of the exact immutable package'}
    plan['id']=digest(plan);folder=ROOT/'state/studies/staged'/plan['id'];folder.mkdir(parents=True)
    _study_snapshot(folder/'plan.json',plan)
    job='staged-study:'+plan['id']
    from .reports import source_hash
    waiting=store.get('process:research',{}).get('source_hash')!=source_hash()
    with store.transaction() as db:
        db.execute('INSERT OR IGNORE INTO jobs(id,kind,payload,status,lease_until,created,updated,result) VALUES (?,?,?,?,?,?,?,?)',
            (job,'staged-study',canonical({'study_id':plan['id']}),'DEFERRED' if waiting else 'PENDING',
             time.time()+60 if waiting else 0,time.time(),time.time(),canonical({'status':'WAITING_WORKER_UPGRADE'}) if waiting else None))
    value={'study_id':plan['id'],'job':job,'plan':str((folder/'plan.json').relative_to(ROOT)),'data_id':m['data_id']}
    current.parent.mkdir(parents=True,exist_ok=True);temp=current.with_suffix('.tmp');temp.write_text(canonical(value));temp.replace(current)
    return value


def counts(manifest,spec,start,end):
    import pandas as pd
    from .staged import features
    result={}
    for pair in manifest['pairs']:
        raw=load_frame(pair,manifest)
        # No validation/holdout candles are examined for training ablation counts.
        raw=raw[raw.date<pd.Timestamp(end,unit='s',tz='UTC')]
        frame=features(raw,Spec.model_validate(spec).params)
        frame=frame[(frame.date>=pd.Timestamp(start,unit='s',tz='UTC'))&frame.on_signal_close]
        trend=frame.indicator_ok&frame.trend_ok&frame.price_ok
        volume=trend&frame.volume_ok;atr=volume&frame.atr_ok
        result[pair]={'complete_closed_bars':len(frame),'trend_and_price':int(trend.sum()),
                      'then_volume':int(volume.sum()),'then_atr':int(atr.sum()),'new_edges':int(frame.pulse.sum())}
    return result


def checkpoint_native(native,start,end,fee):
    value={'metrics':summarize(native['report'],start,end,fee),'artifact':native['artifact'],
           'artifact_sha256':native['artifact_sha256'],'code_hash':native['code_hash'],'receipt':native['receipt'],
           **{k:native[k] for k in ('gate_trace','gate_trace_sha256') if k in native}}
    costs.fold(value)
    return value


def training_search(plan,manifest,p,folder,store):
    if not store.reserve_budget(plan['training_epochs']):return None
    attempt=folder/('attempt-'+uuid.uuid4().hex[:10]);snapshot=attempt/'strategies';snapshot.mkdir(parents=True)
    source=strategy_source(plan['baseline']);(snapshot/source.name).write_bytes(source.read_bytes())
    config=paper_config(plan['baseline'],manifest);config['strategy']='OptimizableStaged'
    config['lab_strategy_path']=str(snapshot);config['lab_code_hash']=plan['strategy_hash']
    args=['--strategy','OptimizableStaged','--timerange',f"{p['train'][0]+p['warmup_seconds']}-{p['train'][1]}",
          '--epochs',str(plan['training_epochs']),'--job-workers','1','--spaces','buy','--random-state',str(plan['seed']),
          '--hyperopt-loss','ProfitDrawDownHyperOptLoss','--analyze-per-epoch','--disable-param-export','--min-trades','5','--print-json']
    receipt=run_engine('hyperopt',config,args,attempt)
    files=list((attempt/'userdata/hyperopt_results').glob('*.fthypt'))
    if len(files)!=1:raise ValueError('Expected exactly one raw native trial archive')
    archive=files[0];trials=[]
    for index,line in enumerate(archive.read_text().splitlines()):
        raw=json.loads(line);spec=Spec.model_validate(plan['baseline']).model_dump()
        spec['params'].update(fast=int(raw['params_dict']['buy_fast']),slow=int(raw['params_dict']['buy_slow']),volume_ratio=float(raw['params_dict']['buy_volume']))
        metrics=summarize(raw['results_metrics'],p['train'][0]+p['warmup_seconds'],p['train'][1],p['fee_per_side'])
        identity=digest({'study':plan['id'],'trial':index,'spec':spec})
        trial={'id':identity,'spec':spec,'native_loss':raw['loss'],'metrics':metrics,'status':'HYPEROPT_TRAIN_ONLY',
               'raw_archive':str(archive.relative_to(ROOT)),'epoch':index,'code_hash':plan['strategy_hash']}
        with store.transaction() as db:
            db.execute('INSERT OR IGNORE INTO experiments(id,created,ended,template,params,data_id,code_hash,status,metrics,evidence) VALUES (?,?,?,?,?,?,?,?,?,?)',
                (identity,time.time(),time.time(),'staged',canonical(spec['params']),manifest['data_id'],plan['strategy_hash'],'HYPEROPT_TRAIN_ONLY',canonical(trial),str(archive.relative_to(ROOT))))
        trials.append(trial)
    if len(trials)!=plan['training_epochs']:raise ValueError('Native search returned an unexpected trial count')
    return {'trials':trials,'receipt':receipt,'raw_archive':str(archive.relative_to(ROOT)),
            'raw_archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'source_hash':plan['strategy_hash'],
            'scope':'TRAINING ONLY; five sampled combinations, not exhaustive/global optimum'}


def finalize(report,manifest,p,folder,store):
    """Preserve existing qualification; one immutable selection and one holdout claim."""
    from .validation import claim_holdout,lookahead
    selected=report['spec'];identity=report['experiment']
    final_folder=folder/'final';final_folder.mkdir(exist_ok=True)
    start,end=p['sealed_test']
    if not claim_holdout(store,p['protocol_id'],identity,start,end):
        value={**report,'status':'INSUFFICIENT','reason':'Original sealed holdout protection prevents this test; no qualification granted'}
        value['version_id']=versions.register(selected,'INSUFFICIENT',value,manifest['data_id'],p['protocol_id'],store)
        return value
    test=final_folder/'test.json'
    if not test.exists():
        if not store.reserve_budget():return None
        native=backtest(selected,manifest,start+p['label_purge_seconds'],end,folder=final_folder/'test')
        _study_snapshot(test,checkpoint_native(native,start+p['label_purge_seconds'],end,p['fee_per_side']))
    bias_path=final_folder/'lookahead.json'
    if not bias_path.exists():
        if not store.reserve_budget():return None
        bias=lookahead(selected,manifest,p,final_folder/('lookahead-'+uuid.uuid4().hex[:8]))
        _study_snapshot(bias_path,bias)
    bias=json.loads(bias_path.read_text());test_value=json.loads(test.read_text());metrics=test_value['metrics']
    recursive=[]
    for pair in sorted(manifest['pairs']):
        path=final_folder/('recursive-'+pair[:3]+'.json')
        if not path.exists():
            if not store.reserve_budget():return None
            attempt=final_folder/('recursive-'+pair[:3]+'-'+uuid.uuid4().hex[:8])
            config=paper_config(selected,manifest)
            config['exchange']['pair_whitelist']=[pair]+[v for v in manifest['pairs'] if v!=pair]
            receipt=run_engine('recursive-analysis',config,['--strategy','StagedStrategy','--timerange',
                f"{p['train'][0]+p['warmup_seconds']}-{p['train'][1]}",'--startup-candle','720','1440','2880'],attempt)
            raw=json.loads((attempt/'recursive-raw.json').read_text())
            changes=[v.get('1440') for v in raw['variance'].values() if '1440' in v]
            passed=all(isinstance(v,(int,float)) and math.isfinite(v) and abs(v)<=1e-8 for v in changes)
            _study_snapshot(path,{'status':'PASSED' if passed else 'RECURSIVE_SENSITIVE','pair':pair,'raw':raw,'receipt':receipt,
                                  'basis':'Relative numeric variance at declared startup1440 <=1e-8; boolean/unverifiable differences fail'})
        recursive.append(json.loads(path.read_text()))
    status='INSUFFICIENT' if metrics['trade_count']<10 else 'REJECTED'
    if (metrics['trade_count']>=10 and metrics['net_after_execution_stress_usd']>0 and metrics['max_drawdown']<=.10 and
        bias['status']=='PASSED' and all(v['status']=='PASSED' for v in recursive)):status='PASSED'
    value={**report,'status':status,'sealed_test_opened':True,'sealed_test':test_value,'lookahead':bias,'recursive':recursive,
           'reason':'Frozen candidate tested once; review all evidence before any human approval'}
    version=versions.register(selected,status,value,manifest['data_id'],p['protocol_id'],store);value['version_id']=version
    with store.transaction() as db:
        db.execute('UPDATE experiments SET status=?,metrics=?,ended=? WHERE id=?',(status,canonical(value),time.time(),identity))
        store.put(db,'holdout:'+p['protocol_id'],{'candidate':identity,'start':start,'end':end,'status':'FINISHED'})
    return value


def run(store,identity):
    if not isinstance(identity,str) or len(identity)!=64 or any(c not in '0123456789abcdef' for c in identity):raise ValueError('Invalid study identity')
    folder=ROOT/'state/studies/staged'/identity;plan=json.loads((folder/'plan.json').read_text())
    if (plan['id']!=identity or digest({k:v for k,v in plan.items() if k!='id'})!=identity or
        plan['strategy_hash']!=code_hash(plan['baseline']) or plan['support_hashes']!=support_hashes() or
        plan['research_source_sha256']!=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()):
        raise ValueError('Registered staged source/plan changed; do not silently rebind')
    manifest=load_manifest(plan['data_id']);p=protocol(manifest,plan['baseline'])
    if p['protocol_id']!=plan['protocol_id']:raise ValueError('Registered staged protocol changed')
    def save(value):
        value.update(at=utc(),study_id=identity,data_id=manifest['data_id'],protocol_id=p['protocol_id'],
                     source_hash=plan['strategy_hash'],specific_approval=False,main_orders_created=False)
        path=ROOT/'reports/staged-strategy-study.json';temp=path.with_suffix('.tmp');temp.write_text(canonical(value));temp.replace(path)
        return value
    def waiting(phase):
        return save({'status':'WAITING_BUDGET','phase':phase,'retry_at':(int(time.time()//86400)+1)*86400+2,
                     'reason':'Shared daily budget; all completed checkpoints preserved'})
    completed=folder/'result.json'
    if completed.exists():
        value=json.loads(completed.read_text());versions.verify(value['specific_version'],store)
        versions.verify_evidence(value)
        return save(value)
    ablations=[]
    for gate in plan['ablations']:
        path=folder/('ablation-'+gate+'.json')
        if not path.exists():
            if not store.reserve_budget():return waiting('ablation:'+gate)
            spec=Spec.model_validate(plan['baseline']).model_dump();spec['params']['gates']=gate
            start=p['train'][0]+p['warmup_seconds'];end=p['train'][1]
            native=backtest(spec,manifest,start,end,folder=folder/('ablation-'+gate))
            value={'spec':spec,'native':checkpoint_native(native,start,end,p['fee_per_side']),
                   'gate_counts':counts(manifest,spec,start,end),'scope':'TRAINING_ONLY'}
            _study_snapshot(path,value)
        value=json.loads(path.read_text());versions.verify_evidence(value);costs.fold(value['native']);ablations.append(value)
    search=folder/'training.json'
    if not search.exists():
        result=training_search(plan,manifest,p,folder/'hyperopt',store)
        if result is None:return waiting('five training epochs')
        _study_snapshot(search,result)
    training=json.loads(search.read_text())
    if hashlib.sha256((ROOT/training['raw_archive']).read_bytes()).hexdigest()!=training['raw_archive_sha256']:
        raise ValueError('Raw native training archive changed')
    selection=folder/'selection.json'
    if not selection.exists():
        eligible=[t for t in training['trials'] if t['metrics']['net_after_execution_stress_usd']>0 and t['metrics']['trade_count']>=5 and math.isfinite(t['native_loss'])]
        winner=min(eligible,key=lambda t:t['native_loss']) if eligible else None
        _study_snapshot(selection,{'spec':winner['spec'] if winner else plan['baseline'],
            'training_trial':winner['id'] if winner else None,'selection_frozen_before_validation':True,
            'purpose':'POSITIVE_TRAINING_CANDIDATE' if winner else 'FIXED_BASELINE_DIAGNOSTIC_NO_TRAINING_CANDIDATE',
            'reason':'Native loss ranks only training; negative training candidates do not advance as profitable'})
    chosen=json.loads(selection.read_text());spec=chosen['spec']
    from .research import find_experiment,experiment_identity
    prior=find_experiment(store,spec,manifest,p);experiment=prior['id'] if prior else experiment_identity(spec,manifest,p)
    checkpoints=ROOT/'state/experiments'/experiment
    needed=sum(not (checkpoints/('window-'+str(i)+'.json')).exists() for i in range(4))
    day=time.strftime('%Y-%m-%d',time.gmtime());rows=store.rows('SELECT used FROM budgets WHERE day=?',(day,));used=rows[0]['used'] if rows else 0
    if used+needed>20:return waiting('frozen train/three validation windows')
    report=evaluate(spec,store,manifest)
    if report['status']=='AWAITING_FINAL_TEST':
        final=finalize(report,manifest,p,folder,store)
        if final is None:return waiting('sealed/bias checks')
        if final.get('status')=='SEALED_TEST_UNAVAILABLE':return save(dict(final,phase='sealed campaign protected'))
        report=final
    attribution=costs.describe(report,False)
    if attribution['status']!='VERIFIED':raise ValueError('Staged native fills failed accounting provenance')
    package=versions.register_experimental(report['version_id'],store) if report['status']=='REJECTED' and report.get('sealed_test_opened') is False else report['version_id']
    _,body,package_folder=versions.verify(package,store)
    summary={'status':'DONE','research_status':report['status'],'specific_version':package,
             'experimental_eligible':versions.verify(package,store)[0]['status']=='EXPERIMENTAL_PAPER_PENDING',
             'ablations':ablations,'training':training,'selection':chosen,'experiment':experiment,'attribution':attribution,
             'sealed_test_opened':report.get('sealed_test_opened',False),
             'limits':['Only five training samples out of27 combinations; no global optimum claim',
                       '125 historical UTC days include training/validation/sealed; not all independent OOS',
                       'Backtest engineering/qualification and natural main-paper trading are separate; no activation']}
    text='# 15分钟多闸门策略：具体版本待审\n\n版本：'+package+'\n\n研究结论：'+report['status']+'。尚未证明未来盈利，未批准、未启用。\n\n'+str(chosen)+'\n\n三个验证窗压力后合计：'+str(attribution['validation_totals']['net_usd'])+'美元；'+str(attribution['validation_totals']['trade_count'])+'笔。\n\n基线EMA20/80、放量1.5、ATR14/价格0.15%—1.2%、收阳且收盘>快EMA。实际冻结参数以上文spec及不可变version.json为准。2ATR/3%固定止损，首次成交8小时，4完整周期冷却；无固定/移动止盈，含成本风险≤10美元。5000/4000与500/1000/2保持。\n\n手续费每侧0.02%，额外每侧0.15%压力另列；同源125日为2026-04-28至2026-08-31前，训练与样本外分离。全部5个训练试验、三版消融、逐笔ZIP及拦截原因见reports/staged-strategy-study.json。\n\n工程与实际主账户自然交易分开验收。具体包未经你批准不会启用，亏损暂停恢复也须你批准。\n'
    review=package_folder/'STAGED-REVIEW.zh-CN.md'
    if review.exists() and review.read_text()!=text:raise ValueError('Immutable staged review changed')
    if not review.exists():review.write_text(text);review.chmod(0o444)
    _study_snapshot(folder/'result.json',summary)
    return save(summary)
