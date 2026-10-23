"use strict";
let csrf="";
const $=id=>document.getElementById(id);
const labels={REJECTED:"已拒绝",HYPEROPT_TRAIN_ONLY:"仅训练结果",DEFERRED:"预算延期",INSUFFICIENT:"证据不足",AWAITING_FINAL_TEST:"待封存验证",APPROVED:"已批准",PASSED:"待人工批准",PENDING:"待执行",EVALUATING:"评估中",RUNNING:"运行中",DONE:"完成",FAILED:"失败",BUDGET_PAUSE:"预算暂停",NEEDS_CLARIFICATION:"待补充条件",DEGRADED:"降级运行",VALIDATED:"结构校验通过",DISABLED_NO_VALIDATED_INCREMENT:"未验证增量，保持禁用",BLOCKED:"受阻",RESEARCH_ONLY_PENDING_INDEPENDENT_VALIDATION:"候选区待独立验证",IDLE:"等待任务",NOT_STARTED:"尚未开始",OBSERVING:"观察中",VERIFIED:"已验证",SOURCE_CHANGED:"源码已变更"};
const text=(tag,value,className)=>{const e=document.createElement(tag);e.textContent=value??"—";if(className)e.className=className;return e;};
const money=n=>n===null||n===undefined?"未知":new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",maximumFractionDigits:2}).format(n);
function toast(value){$("toast").textContent=value;$("toast").style.display="block";setTimeout(()=>$("toast").style.display="none",6500);}
async function api(path,body){const r=await fetch(path,{method:body===undefined?"GET":"POST",headers:body===undefined?{}:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:body===undefined?undefined:JSON.stringify(body)});const v=await r.json();if(!r.ok){const e=new Error(typeof v.detail==="string"?v.detail:JSON.stringify(v.detail));e.status=r.status;throw e;}return v;}
function row(left,right){const e=text("div","", "row");e.append(typeof left==="string"?text("span",left):left,typeof right==="string"?text("span",right,"small"):right);return e;}
function tag(status){return text("span",labels[status]||status,"tag "+status);}
function detail(value){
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
  if(value.execution_rules&&!traces.length){const r=value.execution_rules;brief.append(text("p","记录参数的模板规则："+r.entry+"；退出："+r.signal_exit));}
  if(value.trace_status==="MISSING_PRE_V3")brief.append(text("p","历史实验没有保存提案关联，原始结果保留；不推测当时的模型理由。","muted"));
  for(const c of s.criteria||[])brief.append(row(c.name,(c.display??c.value)+" / 要求 "+c.requirement+" · "+(c.passed?"通过":"未通过")));
  for(const w of s.windows||[]){
   brief.append(text("h3",w.scope),text("p",new Date(w.start*1000).toISOString().slice(0,10)+" → "+new Date(w.end*1000).toISOString().slice(0,10)+" UTC"));
   brief.append(text("p",w.trade_count+" 笔；引擎费用后 "+money(w.engine_profit_usd)+"；附加成本压力 "+money(w.spread_slippage_stress_usd)+"；压力后 "+money(w.net_after_execution_stress_usd)));
   brief.append(text("p","原生回撤 "+(w.max_drawdown*100).toFixed(2)+"%；换手 "+money(w.turnover_usd)+"；平均暴露 "+(w.average_exposure*100).toFixed(2)+"%","small"));
  }
  const b=s.benchmarks||{};
  if(b.cash_profit_usd!=null)brief.append(text("p","同区间基准：现金 "+money(b.cash_profit_usd)+"；20%资金等权持币 "+money(b.equal_weight_hold_20pct_profit_usd)+"；全部资金持币 "+money(b.equal_weight_hold_full_capital_profit_usd)));
  if(s.windows?.length)brief.append(text("p","费用每侧0.6%，已计入引擎损益；另加每侧0.15%的成本压力。","small"));
  for(const line of s.limits||[])brief.append(text("p",line,"muted"));
 }
 $("detail").showModal();
}
function render(v){
 $("brief").replaceChildren(...(v.brief||[]).map(line=>text("p",line)));
 csrf=v.csrf;$("unlock").classList.add("hidden");$("workspace").classList.remove("hidden");
 const a=v.account||{},r=v.risk||{},obs=v.observation||{},monitorAge=(Date.now()/1000)-(v.monitor?.at||0);
 $("equity").textContent=money(a.equity);$("equitynote").textContent=a.reconciled?"已核对 · 含持仓损益与费用":"账本尚未完成核对";
 const rejected=v.experiments.filter(e=>e.status==="REJECTED").length;
 $("experiments").textContent=v.experiments.length+" 项";$("experimentnote").textContent=rejected+" 项拒绝 · "+v.experiments.filter(e=>e.status==="INSUFFICIENT").length+" 项证据不足";
 $("risk").textContent=r.loss_pause?"亏损锁定":r.manual_pause?"手动暂停":r.entry_block?"限制开仓":"允许模拟开仓";
 $("observation").textContent=(obs.observed_active_hours||0).toFixed(1)+" / 24 h";
 $("reboot").textContent=obs.protocol===3?(obs.recovery?.status==="PASSED"?"恢复已通过 · 无需再次重启 Mac":"恢复证据待核验"):(obs.real_reboot_verified?"已观察到真实 Mac 重启":"真实 Mac 重启验收待完成");
 let notice=monitorAge>90?"监督进程状态过期，需查看运行日志。":r.loss_pause?"已触及累计亏损边界；平仓意图保留，恢复需要你批准。":!v.active_version?"研究运行中。当前没有已批准的策略，主模拟账户持有现金；被拒绝的候选无法上线。":r.entry_block?"新开仓受限："+r.entry_block:"已批准策略正在进行现货模拟，研究和复盘独立运行。";
 $("notice").textContent=notice;$("notice").classList.toggle("warn",!!r.loss_pause||monitorAge>90);
 $("updated").textContent=new Date(v.at).toLocaleString("zh-CN",{timeZone:"America/Chicago"});
 const health=$("health");health.replaceChildren();
 const items=[["执行版本",v.active_version?v.active_version.slice(0,16):"无已批准版本"],["历史数据",v.data.status==="VERIFIED"?v.data.start.slice(0,10)+" → "+v.data.end.slice(0,10)+" UTC":v.data.error],["本地模型",labels[v.model.status]||v.model.status],["预测模型",v.ml?.active?"候选验证中":(labels[v.ml?.status]||v.ml?.status||"禁用")],["研究进程",labels[v.research.status]||"启动中"],["模拟执行",v.processes?.trader?.alive?"运行":"等待自动恢复"],["账本核对",a.reconciled?"一致":(a.errors||[]).join("；")],["新开仓限制",r.entry_block||"无"],["费用假设","每侧 0.6%；回测另加每侧 0.15% 成本压力"]];
 for(const [k,val]of items)health.append(text("dt",k),text("dd",val));
 const results=$("results");results.replaceChildren();
 if(!v.experiments.length)results.append(text("p","尚无已完成实验，等待真实执行结果。","muted"));
 else{const table=document.createElement("table");const head=document.createElement("tr");for(const h of["实验","结果","验证交易数","成本压力后损益","结论"])head.append(text("th",h));table.append(head);
 for(const x of v.experiments){const tr=document.createElement("tr");const button=text("button",x.id.slice(0,10));button.onclick=async()=>{try{const data=await api("/api/experiments/"+x.id);detail(data);}catch(e){toast(e.message);}};const id=document.createElement("td");id.append(button);tr.append(id);const status=document.createElement("td");status.append(tag(x.status));tr.append(status,text("td",x.trades),text("td",money(x.net_usd)),text("td",(x.recommendation||"待查看")+"："+x.reason));table.append(tr);}results.append(table);}
 const versions=$("versions");versions.replaceChildren();
 if(!v.versions.length)versions.append(text("p","尚无可供审批的版本。","muted"));
 for(const x of v.versions){const block=document.createElement("div");block.className="row";const info=document.createElement("div");info.append(text("strong",x.spec.template+" · "+x.id.slice(0,12)),document.createElement("br"),tag(x.status));const actions=document.createElement("div");
 const evidence=text("button","查看报告");evidence.onclick=()=>detail({...x.report,research_summary:x.research_summary,execution_rules:x.execution_rules});actions.append(evidence);
 if(x.status==="PASSED"){const approve=text("button","批准版本");approve.onclick=async()=>{try{await api("/api/versions/"+x.id,{action:"approve"});toast("已批准，等待账户空仓后切换");await refresh();}catch(e){toast(e.message);}};actions.append(approve);}
 if(!["REJECTED","APPROVED"].includes(x.status)){const reject=text("button","拒绝");reject.onclick=async()=>{try{await api("/api/versions/"+x.id,{action:"reject"});await refresh();}catch(e){toast(e.message);}};actions.append(reject);}
 block.append(info,actions);versions.append(block);}
 $("positions").replaceChildren();if(!a.positions?.length)$("positions").append(text("p","当前无模拟持仓。","muted"));for(const p of a.positions||[])$("positions").append(row(p.pair+" · "+p.quantity,money(p.value)+" / 未实现 "+money(p.unrealized)));
 $("reports").replaceChildren();for(const name of v.reports){const b=text("button",name);b.onclick=async()=>{try{detail(await api("/api/reports/"+name));}catch(e){toast(e.message);}};$("reports").append(b);}
 $("jobs").replaceChildren();for(const j of v.jobs.slice(0,8))$("jobs").append(row(j.kind+" · "+j.id.slice(0,30),tag(j.status)));
 const timing=$("timing");timing.replaceChildren();
 timing.append(row("总体验收",labels[obs.status]||obs.status),row("原始观察轮",obs.run_id||"原始 v1"));
 if(obs.protocol===3){
  const a=obs.recovery||{},b=obs.stability||{};
  timing.append(row("A · 重启恢复",a.status==="PASSED"?"已通过 · "+a.after_login_recovery_seconds+" 秒 / 120 秒":"证据待核验"));
  timing.append(row("B · 连续稳定运行",(b.continuous_hours||0).toFixed(2)+" / 24 小时 · "+(b.status==="PASSED"?"已通过":labels[b.status]||b.status)));
  timing.append(row("本轮历史健康累计",(b.historical_active_hours||0).toFixed(2)+" 小时 · 旧记录完整保留"));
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
 $("footer").textContent="行情 UTC 存储 / 页面时间 Chicago / "+(v.budgets[0]?.day||"")+" 预算 "+(v.budgets.find(b=>!b.day.startsWith("llm:"))?.used||0)+"/20";
}
async function refresh(){try{const v=await api("/api/state");render(v);}catch(e){if(e.status===401){$("workspace").classList.add("hidden");$("unlock").classList.remove("hidden");}else{$("notice").textContent="状态连接中断，正在等待后台自动恢复；保留上次已读取结果。";$("notice").classList.add("warn");toast(e.message);}}}
document.querySelectorAll("[data-action]").forEach(b=>b.addEventListener("click",async()=>{const action=b.dataset.action;if(action==="liquidate"&&!confirm("确认撤销待处理模拟订单、清空模拟持仓并暂停新开仓？"))return;b.disabled=true;try{await api("/api/control",{action});toast("控制状态已保存");await refresh();}catch(e){toast(e.message);}finally{b.disabled=false;}}));
$("ideaform").addEventListener("submit",async e=>{e.preventDefault();try{await api("/api/ideas",{text:$("idea").value});$("idea").value="";toast("建议已进入研究队列");await refresh();}catch(error){toast(error.message);}});
$("research").addEventListener("click",async()=>{try{await api("/api/research",{});toast("研究任务已安排，仍受预算限制");await refresh();}catch(e){toast(e.message);}});
$("close").addEventListener("click",()=>$("detail").close());
(async()=>{const token=location.hash.slice(1);if(token){history.replaceState(null,"","/");try{const r=await fetch("/api/session",{method:"POST",headers:{"X-Lab-Token":token}});if(!r.ok)toast("本机验证失败");}catch(e){toast(e.message);}}await refresh();setInterval(refresh,10000);})();
