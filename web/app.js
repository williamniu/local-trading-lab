"use strict";
let csrf="";
let session=sessionStorage.getItem("lab_session")||"";
const $=id=>document.getElementById(id);
const labels={EXPERIMENTAL_PAPER_PENDING:"实验模拟待批准",EXPERIMENTAL_PAPER_APPROVED:"实验模拟已批准",CHECKING:"恢复核对中",READY:"核对完成",REJECTED:"已拒绝",HYPEROPT_TRAIN_ONLY:"仅训练结果",DEFERRED:"延期（原因待核对）",WAITING_DATA:"等待数据",WAITING_BUDGET:"等待预算",WAITING_UNKNOWN:"延期原因待核对",INSUFFICIENT:"证据不足",AWAITING_FINAL_TEST:"待封存验证",APPROVED:"已批准",PASSED:"待人工批准",PENDING:"待执行",EVALUATING:"评估中",RUNNING:"运行中",DONE:"完成",FAILED:"失败",BUDGET_PAUSE:"预算暂停",NEEDS_CLARIFICATION:"待补充条件",DEGRADED:"降级运行",VALIDATED:"结构校验通过",DISABLED_NO_VALIDATED_INCREMENT:"未验证增量，保持禁用",BLOCKED:"受阻",RESEARCH_ONLY_PENDING_INDEPENDENT_VALIDATION:"候选区待独立验证",IDLE:"等待任务",NOT_STARTED:"尚未开始",OBSERVING:"观察中",VERIFIED:"已验证",SOURCE_CHANGED:"源码已变更"};
const text=(tag,value,className)=>{const e=document.createElement(tag);e.textContent=value??"—";if(className)e.className=className;return e;};
let quote="USDT";
const money=(n,q)=>n===null||n===undefined?"未知":new Intl.NumberFormat("en-US",{minimumFractionDigits:2,maximumFractionDigits:2}).format(n)+" "+(q||quote);
function toast(value){$("toast").textContent=value;$("toast").style.display="block";setTimeout(()=>$("toast").style.display="none",6500);}
async function api(path,body){const r=await fetch(path,{method:body===undefined?"GET":"POST",headers:{"Authorization":"Bearer "+session,...(body===undefined?{}:{"Content-Type":"application/json","X-CSRF-Token":csrf})},body:body===undefined?undefined:JSON.stringify(body)});const v=await r.json();if(!r.ok){const e=new Error(typeof v.detail==="string"?v.detail:JSON.stringify(v.detail));e.status=r.status;throw e;}return v;}
function moneyOf(n,value){return money(n,value?.quote||value?.execution?.quote_currency||value?.research_summary?.execution?.quote_currency||value?.report?.execution?.quote_currency||"USD");}
function row(left,right){const e=text("div","", "row");e.append(typeof left==="string"?text("span",left):left,typeof right==="string"?text("span",right,"small"):right);return e;}
function tag(status){return text("span",labels[status]||status,"tag "+status);}
function detail(value){
 const money=n=>moneyOf(n,value);
 $("detailtext").textContent=typeof value==="string"?value:JSON.stringify(value,null,2);
 const brief=$("detailbrief"),s=value?.research_summary;brief.replaceChildren();$("rawdetail").open=!s;
 if(s){
  brief.append(text("h3",s.recommendation),text("p",s.reason));
  if(value.text)brief.append(text("h3","你的原始见解"),text("p",value.text));
  const traces=value.research_traces||[value.research_trace].filter(Boolean);
  const mapping=value.proposal?.proposal||value.result?.model_receipt?.output;
  if(!traces.length&&mapping)brief.append(text("p","模型假设（待验证）："+mapping.hypothesis));
  for(const condition of mapping?.unsupported_conditions||[])brief.append(text("p","尚不支持的条件："+condition));
  for(const t of traces){
   const r=t.execution_rules;
   brief.append(text("h3",value.status&&value.status!=="DONE"?"已保存的拟测试规则":t.reused?"复用已有实验":"本次实际规则"));
   brief.append(text("p","模型假设（待验证）："+t.proposal.hypothesis));
   brief.append(text("p","实际入场："+r.entry),text("p","信号退出："+r.signal_exit),text("p",r.other_exits));
   brief.append(text("p","币对："+r.pairs.join("、")+"；未生效参数："+r.unused_params.join("、")));
   brief.append(text("p","实验："+t.experiment_id+"；选择："+t.selection,"small"));
  }
  if(value.execution_rules&&!traces.length){const r=value.execution_rules;brief.append(text("p","记录参数的模板规则："+r.entry+"；退出："+r.signal_exit),text("p","其他退出与风控："+r.other_exits),text("p","信号周期："+r.timeframe));}
  if(value.trace_status==="MISSING_PRE_V3")brief.append(text("p","历史实验没有保存提案关联，原始结果保留；不推测当时的模型理由。","muted"));
  for(const c of s.criteria||[])brief.append(row(c.name,(c.display??c.value)+" / 要求 "+c.requirement+" · "+(c.passed?"通过":"未通过")));
  for(const w of s.windows||[]){
   brief.append(text("h3",w.scope),text("p",new Date(w.start*1000).toISOString().slice(0,10)+" → "+new Date(w.end*1000).toISOString().slice(0,10)+" UTC"));
   brief.append(text("p",w.trade_count+" 笔；引擎费用后 "+money(w.engine_profit_usd)+"；附加成本压力 "+money(w.spread_slippage_stress_usd)+"；压力后 "+money(w.net_after_execution_stress_usd)));
   brief.append(text("p","原生回撤 "+(w.max_drawdown*100).toFixed(2)+"%；换手 "+money(w.turnover_usd)+"；平均暴露 "+(w.average_exposure*100).toFixed(2)+"%","small"));
  }
  const b=s.benchmarks||{};
  if(b.cash_profit_usd!=null)brief.append(text("p","同区间基准：现金 "+money(b.cash_profit_usd)+"；20%资金等权持币 "+money(b.equal_weight_hold_20pct_profit_usd)+"；全部资金持币 "+money(b.equal_weight_hold_full_capital_profit_usd)));
  if(s.windows?.length)brief.append(text("p","本实验费用每侧 "+(s.windows[0].fee_per_side*100).toFixed(2)+"%，已计入引擎损益；另加每侧0.15%的成本压力。","small"));
  for(const line of s.limits||[])brief.append(text("p",line,"muted"));
 }
 if(value?.purpose==="experimental_paper"){
  brief.prepend(text("h3","实验模拟，尚未证明盈利"),text("p","完整版本："+value.id),text("p",value.report.reason),text("p",value.report.fees),text("p","本包场所："+(value.execution?.exchange||"历史 Coinbase Exchange")+"；批准只适用于本包场所和成本。"),text("p","原盈利资格："+value.report.source_status+"；原验证压力后合计："+money(value.report.source_report.validation_net_usd,value.source_quote||"USD")+"（不是主账户损益）"),text("p","保留5000 USDT账本（原USD账本延续）、4000亏损暂停线；单笔500、总入场敞口1000、最多2仓；具体包未经批准不会启用。"));
 }
 if(value?.kind==="MOBILE_RECOVERY"){
  brief.append(text("h3","移动恢复：先核对，再继续"),text("p","当前："+(labels[value.current.status]||value.current.status)),text("p","历史已观测健康累计："+value.observed_healthy_hours+"小时；连续24小时仅作观察"),text("p",value.offline_note),text("p","缺少真实唤醒事件时，移动恢复耗时保持待观察；不借用旧70.394秒。"));
 }
 const costs=value?.cost_attribution;
 if(costs){brief.append(text("h3","原始交易成本归因"));renderCosts(brief,costs,money);}
 if(value?.kind==="COST_REVIEW"){
  $("rawdetail").open=false;brief.append(text("p",value.grouping_scope));
  for(const g of value.groups){const entry=value.entries.find(e=>e.id===g.experiment_ids[0]),p=JSON.parse(entry.params);const name=entry.template==="staged"?"15分钟多闸门 EMA "+p.fast+" / "+p.slow:entry.template==="trend"?"EMA "+p.fast+" / "+p.slow:"RSI(14) "+p.rsi_buy+" / "+p.rsi_sell;brief.append(text("h3",name+(g.experiment_ids.length>1?" · "+g.experiment_ids.length+"条同结果记录":"")));renderCosts(brief,{status:"VERIFIED",validation_totals:g.validation_totals});brief.append(text("p","记录："+g.experiment_ids.map(id=>id.slice(0,10)).join(" / ")+"；完整ID和来源见原始记录。","small"));}
  for(const e of value.entries.filter(e=>e.cost_attribution.status!=="VERIFIED"))brief.append(text("p",e.id.slice(0,10)+"：归因证据不足 · "+e.cost_attribution.reason));
  const study=value.low_turnover_study||{};brief.append(text("h3","EMA32/200 对 EMA25/130"),text("p",study.reason||labels[study.status]||study.status));
  for(const line of value.limits||[])brief.append(text("p",line,"muted"));
 }
 if(value?.kind==="STAGED_STUDY"){
  brief.append(text("h3","15分钟策略：研究与启用分开"),text("p","状态："+(labels[value.status]||value.status)+"；"+(value.phase||labels[value.research_status]||value.research_status||"等待真实结果")));
  if(value.selection){const p=value.selection.spec.params;brief.append(text("p","冻结参数：EMA "+p.fast+" / "+p.slow+"；放量至少 "+p.volume_ratio+" 倍；信号周期15分钟。"),text("p",value.selection.training_trial?"按训练数据冻结一个候选，再检查独立验证窗口。":"训练未找到压力后盈利的候选；这里检查的是预先固定的起点，不代表调参成功。"));}
  for(const x of value.ablations||[]){const m=x.native.metrics,names={trend:"趋势与价格确认",volume:"再加放量过滤",full:"再加波动率过滤"};brief.append(text("h3","训练对照："+names[x.spec.params.gates]),text("p",m.trade_count+"笔；费用后 "+money(m.engine_profit_usd)+"；压力后 "+money(m.net_after_execution_stress_usd)));for(const [pair,g]of Object.entries(x.gate_counts))brief.append(text("p",pair+"：完整15分钟K线 "+g.complete_closed_bars+" 根；趋势与价格 "+g.trend_and_price+" → 放量 "+g.then_volume+" → 波动率 "+g.then_atr+"；本版新触发 "+g.new_edges+" 次。","small"));}
  if(value.training)brief.append(text("p","实际训练搜索 "+value.training.trials.length+"组；全部保留，仅训练排序，未穷尽27组。"));
  if(value.attribution)renderCosts(brief,value.attribution,money);
  if(value.specific_version)brief.append(text("p","具体版本："+value.specific_version),text("p",value.experimental_eligible?"实验模拟待你审批，尚未证明盈利。":"按原资格规则显示结果；证据不足不能启用。"));
  for(const line of ["上述闸门计数是行情条件统计；实际成交还受冷却、资金与风险检查影响。","本轮只做有限训练搜索，未穷尽27种组合；125日包含训练、独立验证与封存。","历史回测、工程验证与主账户自然交易分开验收；未经你批准，不启用具体版本。"])brief.append(text("p",line,"muted"));
 }
 $("detail").showModal();
}
function renderCosts(target,cost,money=n=>moneyOf(n,cost)){
 if(cost.status!=="VERIFIED"){target.append(text("p","证据不足："+cost.reason));return;}
 const t=cost.validation_totals;
 target.append(text("p","验证窗口合计：价格毛收益 "+money(t.price_gross_usd)+" − 原生费用 "+money(t.native_fees_usd)+" − 额外压力 "+money(t.extra_cost_stress_usd)+" = 压力后 "+money(t.net_usd)));
 target.append(text("p",t.trade_count+"笔 · 换手 "+money(t.turnover_usd)+" · "+Object.entries(t.exit_reasons).map(([k,n])=>({exit_signal:"信号退出",force_exit:"窗口末平仓",roi:"止盈",time_exit:"持有满24小时",time_exit_8h:"首次成交满8小时",trend_exit:"趋势退出",initial_stop:"初始止损",entry_risk_overrun:"成交风险超预算",protection_unverified:"保护状态待核对",risk_liquidation:"账户风控清仓",stop_loss:"止损"}[k]||k)+" "+n+"笔").join("、")));
 for(const w of cost.windows||[])target.append(text("p",w.scope+"：毛收益 "+money(w.price_gross_usd)+"；费用 "+money(w.native_fees_usd)+"；压力后 "+money(w.net_usd)+"；"+w.trade_count+"笔","small"));
 for(const line of cost.limits||[])target.append(text("p",line,"muted"));
}
function render(v){
 quote=v.execution?.quote_currency||"USDT";
 $("brief").replaceChildren(...(v.brief||[]).map(line=>text("p",line)));
 const study=v.staged_study||{},totals=study.validation_totals;
 $("stagedsummary").replaceChildren(text("p","研究状态："+(labels[study.status]||study.status||"待研究")+" · "+(study.phase||labels[study.research_status]||study.research_status||"准备真实实验")),text("p","训练搜索 "+(study.training_trials||0)+"组；主账户仍须具体版本审批。"));
 if(totals)$("stagedsummary").append(text("p","独立验证："+totals.trade_count+"笔，原生费用后 "+money(totals.engine_profit_usd,study.quote||"USD")+"，压力后 "+money(totals.net_usd,study.quote||"USD")));

 csrf=v.csrf;$("unlock").classList.add("hidden");$("workspace").classList.remove("hidden");
 const a=v.account||{},r=v.risk||{},obs=v.observation||{},monitorAge=(Date.now()/1000)-(v.monitor?.at||0);
 $("equity").textContent=money(a.equity);$("equitynote").textContent=a.reconciled?"已核对 · 含持仓损益与费用":"账本尚未完成核对";
 const rejected=v.experiments.filter(e=>e.status==="REJECTED").length;
 $("experiments").textContent=v.experiments.length+" 项";$("experimentnote").textContent=rejected+" 项拒绝 · "+v.experiments.filter(e=>e.status==="INSUFFICIENT").length+" 项证据不足";
 $("risk").textContent=r.loss_pause?"亏损锁定":r.manual_pause?"手动暂停":r.entry_block?"限制开仓":"允许模拟开仓";
 $("observation").textContent=labels[v.recovery?.current?.status]||"恢复核对中";
 $("reboot").textContent="合盖后先核对再继续 · 24小时仅作观察";
 let notice=monitorAge>90?"监督进程状态过期，需查看运行日志。":r.loss_pause?"已触及累计亏损边界；平仓意图保留，恢复需要你批准。":!v.active_version?"研究运行中。当前没有已批准的策略，主模拟账户持有现金；实验包待你单独审阅批准，不自动启用。":r.entry_block?"新开仓受限："+r.entry_block:"已批准策略正在进行现货模拟，研究和复盘独立运行。";
 $("notice").textContent=notice;$("notice").classList.toggle("warn",!!r.loss_pause||monitorAge>90);
 $("updated").textContent=new Date(v.at).toLocaleString("zh-CN",{timeZone:"America/Chicago"});
 const health=$("health");health.replaceChildren();
 const items=[["执行版本",v.active_version?v.active_version.slice(0,16):"无已批准版本"],["历史数据",v.data.status==="VERIFIED"?v.data.start.slice(0,10)+" → "+v.data.end.slice(0,10)+" UTC · "+v.data.complete_days+"完整天"+(v.data.research_eligible?"":"（不足90天研究资格）"):v.data.error],["本地模型",labels[v.model.status]||v.model.status],["预测模型",v.ml?.active?"候选验证中":(labels[v.ml?.status]||v.ml?.status||"禁用")],["研究进程",labels[v.research.status]||"启动中"],["模拟执行",v.processes?.trader?.alive?"运行":"等待自动恢复"],["账本核对",a.reconciled?"一致":(a.errors||[]).join("；")],["新开仓限制",r.entry_block||"无"],["行情与费用",(v.execution?.exchange||"UNKNOWN")+" · 市价每侧 "+((v.execution?.fee_per_side||0)*100).toFixed(2)+"%；回测另加每侧0.15%压力"]];
 for(const [k,val]of items)health.append(text("dt",k),text("dd",val));
 const results=$("results");results.replaceChildren();
 if(!v.experiments.length)results.append(text("p","尚无已完成实验，等待真实执行结果。","muted"));
 else{const table=document.createElement("table");const head=document.createElement("tr");for(const h of["实验","结果","验证交易数","成本压力后损益","结论"])head.append(text("th",h));table.append(head);
 for(const x of v.experiments){const tr=document.createElement("tr");const button=text("button",x.id.slice(0,10));button.onclick=async()=>{try{const data=await api("/api/experiments/"+x.id);detail(data);}catch(e){toast(e.message);}};const id=document.createElement("td");id.append(button);tr.append(id);const status=document.createElement("td");status.append(tag(x.status));tr.append(status,text("td",x.trades),text("td",money(x.net_usd,x.quote||"USD")),text("td",(x.recommendation||"待查看")+"："+x.reason));table.append(tr);}results.append(table);}
 const versions=$("versions");versions.replaceChildren();
 if(!v.versions.length)versions.append(text("p","尚无可供审批的版本。","muted"));
 for(const x of v.versions){const compatible=!!x.execution&&!!v.execution&&x.execution.exchange===v.execution.exchange&&x.execution?.fee_per_side===v.execution?.fee_per_side&&(x.execution?.quote_currency||"USD")===(v.execution?.quote_currency||"USD");const block=document.createElement("div");block.className="row";const info=document.createElement("div");info.append(text("strong",x.spec.template+" · "+x.id.slice(0,12)+(compatible?"":" · 历史场所，当前不可启用")),document.createElement("br"),tag(x.status));const actions=document.createElement("div");
 const evidence=text("button","查看报告");evidence.onclick=()=>detail({...x.report,...x,research_summary:x.research_summary,execution_rules:x.execution_rules});actions.append(evidence);
 if(x.purpose==="experimental_paper"){block.classList.add("experimental-version");info.classList.add("experimental-info");info.append(text("p","实验、尚未证明盈利；原验证结论仍为 "+x.report.source_status),text("p",x.id,"small"));}
 if(compatible&&x.status==="PASSED"){const approve=text("button","批准版本");approve.onclick=async()=>{try{await api("/api/versions/"+x.id,{action:"approve"});toast("已批准，等待账户空仓后切换");await refresh();}catch(e){toast(e.message);}};actions.append(approve);}
 if(compatible&&x.status==="EXPERIMENTAL_PAPER_PENDING"){const approve=text("button","批准实验模拟");approve.dataset.experimentalVersion=x.id;approve.onclick=async()=>{if(!confirm("仅批准此实验模拟包，尚未证明盈利。原盈利筛选仍被拒绝。版本："+x.id+"；原验证压力后："+money(x.report.source_report.validation_net_usd,x.source_quote||"USD")+"。保留4000持久亏损暂停线；合盖时不能执行实时止损。确认启用？"))return;try{await api("/api/versions/"+x.id,{action:"approve_experimental"});toast("实验模拟已批准，等待账户空仓核对后切换");await refresh();}catch(e){toast(e.message);}};actions.append(approve);}
 if(!["REJECTED","APPROVED","EXPERIMENTAL_PAPER_APPROVED"].includes(x.status)){const reject=text("button","拒绝");reject.onclick=async()=>{try{await api("/api/versions/"+x.id,{action:"reject"});await refresh();}catch(e){toast(e.message);}};actions.append(reject);}
 block.append(info,actions);versions.append(block);}
 $("positions").replaceChildren();if(!a.positions?.length)$("positions").append(text("p","当前无模拟持仓。","muted"));for(const p of a.positions||[])$("positions").append(row(p.pair+" · "+p.quantity,money(p.value)+" / 未实现 "+money(p.unrealized)));
 $("reports").replaceChildren();for(const name of v.reports){const b=text("button",name);b.onclick=async()=>{try{detail(await api("/api/reports/"+name));}catch(e){toast(e.message);}};$("reports").append(b);}
 const jobs=$("jobs");jobs.replaceChildren();const summary=v.task_summary;
 if(summary){const c=summary.counts;jobs.append(text("p","全部任务记录 "+summary.total+" · 等待数据 "+(c.WAITING_DATA||0)+" · 等待预算 "+(c.WAITING_BUDGET||0)+" · 原因待核对 "+(c.WAITING_UNKNOWN||0)+" · 失败 "+(c.FAILED||0),"muted"));}
 jobs.append(text("p","下方展示最近 "+Math.min(v.jobs.length,8)+" 条记录。","small"));
 for(const j of v.jobs.slice(0,8)){const info=text("div","");info.style.minWidth="0";info.style.overflowWrap="anywhere";info.append(text("span",j.kind+" · "+j.id.slice(0,30)));if(j.wait_reason)info.append(text("p",j.wait_reason,"small"));const item=row(info,tag(j.display_status||j.status));item.style.alignItems="flex-start";jobs.append(item);}
 const timing=$("timing");timing.replaceChildren();
 const recovery=v.recovery||{},current=recovery.current||{};
 timing.append(row("当前工作流",current.status==="READY"?(v.active_version?(v.execution_purpose==="experimental_paper"?"实验模拟，尚未证明盈利":"已批准版本模拟运行"):"基础设施已核对，待策略批准"):"恢复核对中，停止新开仓"));
 timing.append(row("历史已观测健康累计",recovery.observed_healthy_hours==null?"证据不足":recovery.observed_healthy_hours.toFixed(2)+" 小时（跨版本，仅观察）"));
 timing.append(row("本恢复路径确认休眠",recovery.confirmed_resume_sleep_seconds==null?"尚无真实事件":recovery.confirmed_resume_sleep_seconds.toFixed(1)+" 秒"));
 timing.append(row("唤醒至完成核对",current.wake_to_ready_seconds==null?"待自然唤醒实测":current.wake_to_ready_seconds.toFixed(2)+" 秒"));
 timing.append(row("首次确认行情连通至恢复",current.network_to_ready_seconds==null?"尚未核对":current.network_to_ready_seconds.toFixed(2)+" 秒"));
 timing.append(row("在线异常观测",recovery.observed_online_fault_seconds==null?"证据不足":recovery.observed_online_fault_seconds.toFixed(1)+" 秒（有行情连通证据）"));
 const mobile=text("button","查看移动恢复证据");mobile.onclick=()=>detail(recovery);timing.append(mobile);
 if(v.execution_purpose==="experimental_paper")$("notice").textContent+=" · 实验模拟，尚未证明盈利";
 timing.append(text("h3","历史验收记录（不再阻挡工作流）"));
 timing.append(row("旧协议验收",labels[obs.status]||obs.status),row("原始观察轮",obs.run_id||"原始 v1"));
 if(obs.protocol===3){
  const a=obs.recovery||{},b=obs.stability||{};
  timing.append(row("A · 重启恢复",a.status==="PASSED"?"已通过 · "+a.after_login_recovery_seconds+" 秒 / 120 秒":"证据待核验"));
  timing.append(row("B · 连续稳定运行",obs.evidence_errors?.length?"本版不适用旧兼容协议；原结果保留":(b.continuous_hours||0).toFixed(2)+" / 24 小时 · "+(b.status==="PASSED"?"已通过":labels[b.status]||b.status)));
  timing.append(row("本轮历史健康累计",obs.evidence_errors?.length?"请查看原始历史记录（未清零）":(b.historical_active_hours||0).toFixed(2)+" 小时 · 旧记录完整保留"));
  if(b.window_started_at)timing.append(row("当前连续窗口起点",new Date(b.window_started_at).toLocaleString("zh-CN",{timeZone:"America/Chicago"})));
  const evidence=text("button","查看独立验收证据与中断记录");evidence.onclick=()=>detail(obs);timing.append(evidence);
 }
 else timing.append(row("有效健康运行",(obs.observed_active_hours||0).toFixed(2)+" / 24 小时"));
 timing.append(row("登录前观测离线",obs.pre_login_offline_seconds==null?"等待计时证据":obs.pre_login_offline_seconds+" 秒（从末次采样估算）"),row("登录后完整恢复",obs.after_login_recovery_seconds==null?"等待计时证据":obs.after_login_recovery_seconds+" 秒"));
 if(obs.timing_errors?.length||obs.unexplained_gaps_seconds?.length||obs.clock_errors?.length){const b=text("button","查看未通过原因");b.onclick=()=>detail(obs);timing.append(b);}
 const phase=v.startup?.phases||{},created=v.startup?.process_at;
 for(const [name,key] of [["本次进程至导入完成","imports_ready"],["本次进程至数据库就绪","database_ready"],["本次进程至页面响应","page_ready"],["本次进程至完整就绪","full_ready"]])timing.append(row(name,created&&phase[key]?Math.max(0,phase[key].at-created).toFixed(2)+" 秒":"尚未就绪"));
 for(const old of obs.history||[]){const b=text("button",old.run_id+(old.archived?" · 已存档":" · 当前"));b.onclick=async()=>{try{detail(await api("/api/observations/"+old.run_id));}catch(e){toast(e.message);}};timing.append(b);}
 const res=v.resources;$("resources").replaceChildren(row("整机 CPU",(res.cpu_percent??"—")+"%"),row("可用内存",(res.available_memory_gib??"—")+" GiB"),row("可用磁盘",(res.disk_free_gib??"—")+" GiB"));
 $("ideas").replaceChildren();for(const idea of v.ideas.slice(0,4)){const b=text("button",idea.text.slice(0,60));b.onclick=async()=>{try{detail(await api("/api/ideas/"+idea.id));}catch(e){toast(e.message);}};$("ideas").append(row(b,tag(idea.status)));}
 $("events").replaceChildren();for(const e of v.events.slice(0,8)){const b=text("button","详情");b.onclick=()=>detail(JSON.parse(e.detail));$("events").append(row(new Date(e.at*1000).toLocaleTimeString("zh-CN",{timeZone:"America/Chicago"})+" · "+e.kind,b));}
 const budget=v.trial_budget;
 $("footer").textContent="行情 UTC 存储 / 页面时间 Chicago / "+(budget?"UTC "+budget.day+" 实验预算："+(budget.recorded?budget.used+"/"+budget.limit:"今日无消耗记录，上限 "+budget.limit):"今日实验预算待核对");
}
async function refresh(){try{const v=await api("/api/state");render(v);}catch(e){if(e.status===401){session="";sessionStorage.removeItem("lab_session");$("workspace").classList.add("hidden");$("unlock").classList.remove("hidden");}else{$("notice").textContent="连接中断：后台会自动恢复，请重新双击 Trading Lab.app 连接当前工作台。上次读取结果保留。";$("notice").classList.add("warn");toast(e.message);}}}
document.querySelectorAll("[data-action]").forEach(b=>b.addEventListener("click",async()=>{const action=b.dataset.action;if(action==="liquidate"&&!confirm("确认撤销待处理模拟订单、清空模拟持仓并暂停新开仓？"))return;b.disabled=true;try{await api("/api/control",{action});toast("控制状态已保存");await refresh();}catch(e){toast(e.message);}finally{b.disabled=false;}}));
$("ideaform").addEventListener("submit",async e=>{e.preventDefault();try{await api("/api/ideas",{text:$("idea").value});$("idea").value="";toast("建议已进入研究队列");await refresh();}catch(error){toast(error.message);}});
$("research").addEventListener("click",async()=>{try{await api("/api/research",{});toast("研究任务已安排，仍受预算限制");await refresh();}catch(e){toast(e.message);}});
$("close").addEventListener("click",()=>$("detail").close());
$("costs").addEventListener("click",async()=>{try{detail(await api("/api/costs"));}catch(e){toast(e.message);}});
$("tasks").addEventListener("click",async()=>{try{detail((await api("/api/tasks")).markdown);}catch(e){toast(e.message);}});
(async()=>{const token=new URLSearchParams(location.hash.slice(1)).get("pair");if(location.hash)history.replaceState(null,"","/");if(token){try{const r=await fetch("/api/session",{method:"POST",credentials:"omit",headers:{"X-Lab-Token":token}});if(!r.ok)throw new Error("连接凭证已失效，请重新双击 Trading Lab.app");session=(await r.json()).session;sessionStorage.setItem("lab_session",session);}catch(e){toast(e.message);}}await refresh();setInterval(refresh,10000);})();

$("staged").onclick=async()=>{try{detail(await api("/api/staged"));}catch(e){toast(e.message);}};
