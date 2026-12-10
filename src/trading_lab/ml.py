"""One CPU candidate benchmark, never a live/retraining deployment."""
import hashlib
import json
import time
import uuid

from .data import load_manifest
from .engine import paper_config,run_engine,read_backtest,code_hash
from .evaluation import summarize
from .research import protocol
from .store import ROOT,Store,canonical,utc


def benchmark():
    store=Store();m=load_manifest();p=protocol(m)
    if not store.reserve_budget():
        raise RuntimeError("Daily experiment budget exhausted")
    folder=ROOT/"state/ml-candidates"/uuid.uuid4().hex;folder.mkdir(parents=True)
    start,end=p["validation_folds"][0];start+=p["label_purge_seconds"]
    config=paper_config({},m)
    config["strategy"]="LabFreqaiStrategy"
    config["freqai"]={
        "enabled":True,"identifier":"candidate-"+folder.name,
        "train_period_days":30,"backtest_period_days":7,"save_backtest_models":True,
        "purge_old_models":0,"activate_tensorboard":False,"data_kitchen_thread_count":1,
        "feature_parameters":{"include_timeframes":["5m"],"include_corr_pairlist":[],
            "label_period_candles":12,"include_shifted_candles":0,
            "indicator_periods_candles":[14],"principal_component_analysis":False,
            "use_SVM_to_remove_outliers":False,"DI_threshold":0},
        "data_split_parameters":{"test_size":0,"shuffle":False},
        "model_training_parameters":{"n_estimators":30,"max_depth":3,"num_leaves":7,
                                     "learning_rate":.05,"n_jobs":1,"verbosity":-1,"random_state":1729}}
    report={"at":utc(),"mode":"CANDIDATE_BACKTEST_ONLY","active":False,"data_id":m["data_id"],
            "label":"future 12 five-minute closes return","label_horizon_seconds":3600,
            "purge":"last 12 training rows removed; no random internal validation split",
            "features":["one-candle return","14-candle RSI","high-low range/close"],
            "entry":"same trend baseline, filtered by predicted return >1.5%; prediction is not a calibrated probability",
            "code_hash":code_hash(),
            "model_source_hash":hashlib.sha256((ROOT/"models/PurgedLightGBM.py").read_bytes()).hexdigest(),
            "strategy_source_hash":hashlib.sha256((ROOT/"strategies/LabFreqaiStrategy.py").read_bytes()).hexdigest()}
    try:
        receipt=run_engine("backtesting",config,
            ["--strategy","LabFreqaiStrategy","--freqaimodel","PurgedLightGBM",
             "--freqaimodel-path",str(ROOT/"models"),"--timerange",f"{start}-{end}",
             "--cache","none","--export","trades","--backtest-directory",str(folder)],folder)
        models=list((folder/"userdata/models").rglob("*_model.joblib"))
        if not models:
            raise RuntimeError("No trained model artifact was produced")
        report["trained_model_count"]=len(models)
        report["trained_models"]=[{"file":str(path.relative_to(ROOT)),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()} for path in models]
        result,artifact=read_backtest(folder)
        metrics=summarize(result,start,end,p["fee_per_side"])
        baseline_rows=store.rows("SELECT metrics FROM experiments WHERE template='trend' AND status!='RUNNING' ORDER BY created LIMIT 1")
        baseline=json.loads(baseline_rows[0]["metrics"])["folds"][1]["metrics"] if baseline_rows else None
        enough=metrics["trade_count"]>=30
        increment=bool(baseline and enough and metrics["net_after_execution_stress_usd"]>0 and
                       metrics["net_after_execution_stress_usd"]>baseline["net_after_execution_stress_usd"])
        report.update({"receipt":receipt,"artifact":artifact,"metrics":metrics,"baseline":baseline,
                       "increment_evidence":increment,
                       "status":"RESEARCH_ONLY_PENDING_INDEPENDENT_VALIDATION" if increment else "DISABLED_NO_VALIDATED_INCREMENT",
                       "reason":"The candidate still needs an independent sealed validation and a version approval" if increment else "Not enough after-cost evidence of a gain; kept disabled"})
    except Exception as exc:
        report.update({"status":"BLOCKED","error":str(exc),"reason":"Training or compatibility check failed; execution keeps the existing non-ML path"})
    (folder/"benchmark.json").write_text(canonical(report))
    (ROOT/"reports/ml-benchmark.json").write_text(canonical(report))
    store.set("ml_status",report)
    store.event("FREQAI_BENCHMARK",{"status":report["status"],"active":False,"evidence":str((folder/"benchmark.json").relative_to(ROOT))})
    return report
