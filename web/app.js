"use strict";
let csrf="";
let session=sessionStorage.getItem("lab_session")||"";
const $=id=>document.getElementById(id);
const labels={EXPERIMENTAL_PAPER_PENDING:"Experimental paper run awaiting approval",EXPERIMENTAL_PAPER_APPROVED:"Experimental paper run approved",CHECKING:"reconciling",READY:"reconciled",REJECTED:"Rejected",HYPEROPT_TRAIN_ONLY:"Training result only",DEFERRED:"Deferred (reason to check)",WAITING_DATA:"Waiting for data",WAITING_BUDGET:"Waiting for budget",WAITING_UNKNOWN:"Deferred, reason to check",INSUFFICIENT:"Insufficient evidence",AWAITING_FINAL_TEST:"Awaiting sealed test",APPROVED:"Approved",PASSED:"Awaiting human approval",PENDING:"Pending",EVALUATING:"Evaluating",RUNNING:"Running",DONE:"Done",FAILED:"Failed",BUDGET_PAUSE:"Budget pause",NEEDS_CLARIFICATION:"Needs more detail",DEGRADED:"Degraded",VALIDATED:"Structure validated",DISABLED_NO_VALIDATED_INCREMENT:"No validated gain, kept disabled",BLOCKED:"Blocked",RESEARCH_ONLY_PENDING_INDEPENDENT_VALIDATION:"Candidate awaiting independent validation",IDLE:"Idle",NOT_STARTED:"Not started",OBSERVING:"Observing",VERIFIED:"Verified",SOURCE_CHANGED:"Source changed"};
const text=(tag,value,className)=>{const e=document.createElement(tag);e.textContent=value??"—";if(className)e.className=className;return e;};
let quote="USDT";
let lastEquity=null;
const money=(n,q)=>n===null||n===undefined?"unknown":new Intl.NumberFormat("en-US",{minimumFractionDigits:2,maximumFractionDigits:2}).format(n)+" "+(q||quote);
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
  if(value.text)brief.append(text("h3","Your original idea"),text("p",value.text));
  const traces=value.research_traces||[value.research_trace].filter(Boolean);
  const mapping=value.proposal?.proposal||value.result?.model_receipt?.output;
  if(!traces.length&&mapping)brief.append(text("p","Model hypothesis (unverified): "+mapping.hypothesis));
  for(const condition of mapping?.unsupported_conditions||[])brief.append(text("p","Condition not supported yet: "+condition));
  for(const t of traces){
   const r=t.execution_rules;
   brief.append(text("h3",value.status&&value.status!=="DONE"?"Saved rules to test":t.reused?"Reused an existing experiment":"Rules as run"));
   brief.append(text("p","Model hypothesis (unverified): "+t.proposal.hypothesis));
   brief.append(text("p","Entry as run: "+r.entry),text("p","Signal exit: "+r.signal_exit),text("p",r.other_exits));
   brief.append(text("p","Pairs: "+r.pairs.join(", ")+"; unused parameters: "+r.unused_params.join(", ")));
   brief.append(text("p","Experiment: "+t.experiment_id+"; selection: "+t.selection,"small"));
  }
  if(value.execution_rules&&!traces.length){const r=value.execution_rules;brief.append(text("p","Template rules for the recorded parameters: "+r.entry+"; exit: "+r.signal_exit),text("p","Other exits and risk controls: "+r.other_exits),text("p","Signal timeframe: "+r.timeframe));}
  if(value.trace_status==="MISSING_PRE_V3")brief.append(text("p","This older experiment did not save its proposal link. The raw result is kept; the model's reasoning at the time is not guessed.","muted"));
  for(const c of s.criteria||[])brief.append(row(c.name,(c.display??c.value)+" / required "+c.requirement+" · "+(c.passed?"pass":"fail")));
  for(const w of s.windows||[]){
   brief.append(text("h3",w.scope),text("p",new Date(w.start*1000).toISOString().slice(0,10)+" → "+new Date(w.end*1000).toISOString().slice(0,10)+" UTC"));
   brief.append(text("p",w.trade_count+" trades; after engine fees "+money(w.engine_profit_usd)+"; extra cost stress "+money(w.spread_slippage_stress_usd)+"; after stress "+money(w.net_after_execution_stress_usd)));
   brief.append(text("p","Native drawdown "+(w.max_drawdown*100).toFixed(2)+"%; turnover "+money(w.turnover_usd)+"; average exposure "+(w.average_exposure*100).toFixed(2)+"%","small"));
  }
  const b=s.benchmarks||{};
  if(b.cash_profit_usd!=null)brief.append(text("p","Benchmarks over the same window: cash "+money(b.cash_profit_usd)+"; equal-weight hold, 20% of capital "+money(b.equal_weight_hold_20pct_profit_usd)+"; equal-weight hold, all capital "+money(b.equal_weight_hold_full_capital_profit_usd)));
  if(s.windows?.length)brief.append(text("p","Fees in this experiment: "+(s.windows[0].fee_per_side*100).toFixed(2)+"% per side, included in engine P&L, plus 0.15% per side of cost stress.","small"));
  for(const line of s.limits||[])brief.append(text("p",line,"muted"));
 }
 if(value?.purpose==="experimental_paper"){
  brief.prepend(text("h3","Experimental paper run; not shown to be profitable"),text("p","Full version: "+value.id),text("p",value.report.reason),text("p",value.report.fees),text("p","Venue for this package: "+(value.execution?.exchange||"historical Coinbase Exchange")+". Approval covers only this venue and its costs."),text("p","Original profit eligibility: "+value.report.source_status+"; original validation total after stress: "+money(value.report.source_report.validation_net_usd,value.source_quote||"USD")+" (not main-account P&L)"),text("p","Keeps the 5,000 USDT ledger (continues the USD ledger) and the 4,000 loss pause; 500 per trade, 1,000 total entry exposure, at most 2 positions. No package runs without your approval."));
 }
 if(value?.kind==="MOBILE_RECOVERY"){
  brief.append(text("h3","Mobile recovery: reconcile, then continue"),text("p","Now: "+(labels[value.current.status]||value.current.status)),text("p","Observed healthy time so far: "+value.observed_healthy_hours+" h; 24 continuous hours is observation only"),text("p",value.offline_note),text("p","Without a real wake event, mobile recovery time stays unmeasured; the old 70.394 s is not borrowed."));
 }
 const costs=value?.cost_attribution;
 if(costs){brief.append(text("h3","Raw trade cost attribution"));renderCosts(brief,costs,money);}
 if(value?.kind==="COST_REVIEW"){
  $("rawdetail").open=false;brief.append(text("p",value.grouping_scope));
  for(const g of value.groups){const entry=value.entries.find(e=>e.id===g.experiment_ids[0]),p=JSON.parse(entry.params);const name=entry.template==="staged"?"15-min multi-gate EMA "+p.fast+" / "+p.slow:entry.template==="trend"?"EMA "+p.fast+" / "+p.slow:"RSI(14) "+p.rsi_buy+" / "+p.rsi_sell;brief.append(text("h3",name+(g.experiment_ids.length>1?" · "+g.experiment_ids.length+" records with identical results":"")));renderCosts(brief,{status:"VERIFIED",validation_totals:g.validation_totals});brief.append(text("p","Records: "+g.experiment_ids.map(id=>id.slice(0,10)).join(" / ")+". Full IDs and sources are in the raw record.","small"));}
  for(const e of value.entries.filter(e=>e.cost_attribution.status!=="VERIFIED"))brief.append(text("p",e.id.slice(0,10)+": insufficient attribution evidence · "+e.cost_attribution.reason));
  const study=value.low_turnover_study||{};brief.append(text("h3","EMA32/200 vs EMA25/130"),text("p",study.reason||labels[study.status]||study.status));
  for(const line of value.limits||[])brief.append(text("p",line,"muted"));
 }
 if(value?.kind==="STAGED_STUDY"){
  brief.append(text("h3","15-minute strategy: research and activation are separate"),text("p","Status: "+(labels[value.status]||value.status)+"; "+(value.phase||labels[value.research_status]||value.research_status||"waiting for real results")));
  if(value.selection){const p=value.selection.spec.params;brief.append(text("p","Frozen parameters: EMA "+p.fast+" / "+p.slow+"; volume at least "+p.volume_ratio+"×; 15-minute signals."),text("p",value.selection.training_trial?"One candidate frozen on training data, then checked on the independent validation window.":"Training found no candidate profitable after stress. This checks the pre-fixed starting point; it does not mean tuning worked."));}
  for(const x of value.ablations||[]){const m=x.native.metrics,names={trend:"Trend and price confirmation",volume:"Plus volume filter",full:"Plus volatility filter"};brief.append(text("h3","Training ablation: "+names[x.spec.params.gates]),text("p",m.trade_count+" trades; after fees "+money(m.engine_profit_usd)+"; after stress "+money(m.net_after_execution_stress_usd)));for(const [pair,g]of Object.entries(x.gate_counts))brief.append(text("p",pair+": complete 15-min bars "+g.complete_closed_bars+"; trend and price "+g.trend_and_price+" → volume "+g.then_volume+" → volatility "+g.then_atr+"; new triggers in this version "+g.new_edges+".","small"));}
  if(value.training)brief.append(text("p","Training search ran "+value.training.trials.length+" settings; all kept, ranked on training only, not all 27 tried."));
  if(value.attribution)renderCosts(brief,value.attribution,money);
  if(value.specific_version)brief.append(text("p","Specific version: "+value.specific_version),text("p",value.experimental_eligible?"Experimental paper run waits for your approval; not shown to be profitable.":"Shown under the original eligibility rule; insufficient evidence cannot be activated."));
  for(const line of ["Gate counts are market-condition counts; actual fills also depend on cooldowns, capital and risk checks.","This round ran a limited training search, not all 27 combinations; the 125 days cover training, independent validation and the sealed window.","Backtests, engineering checks and main-account trading are accepted separately; no specific version runs without your approval."])brief.append(text("p",line,"muted"));
 }
 $("detail").showModal();
}
function renderCosts(target,cost,money=n=>moneyOf(n,cost)){
 if(cost.status!=="VERIFIED"){target.append(text("p","Insufficient evidence: "+cost.reason));return;}
 const t=cost.validation_totals;
 target.append(text("p","Validation total: price gross "+money(t.price_gross_usd)+" − native fees "+money(t.native_fees_usd)+" − extra stress "+money(t.extra_cost_stress_usd)+" = after stress "+money(t.net_usd)));
 target.append(text("p",t.trade_count+" trades · turnover "+money(t.turnover_usd)+" · "+Object.entries(t.exit_reasons).map(([k,n])=>({exit_signal:"signal exit",force_exit:"closed at window end",roi:"take profit",time_exit:"held 24 h",time_exit_8h:"8 h after first fill",trend_exit:"trend exit",initial_stop:"initial stop",entry_risk_overrun:"fill risk over budget",protection_unverified:"protection unverified",risk_liquidation:"risk liquidation",stop_loss:"stop loss"}[k]||k)+" "+n).join(", ")));
 for(const w of cost.windows||[])target.append(text("p",w.scope+": gross "+money(w.price_gross_usd)+"; fees "+money(w.native_fees_usd)+"; after stress "+money(w.net_usd)+"; "+w.trade_count+" trades","small"));
 for(const line of cost.limits||[])target.append(text("p",line,"muted"));
}
const fmt=(n,d=2)=>new Intl.NumberFormat("en-US",{minimumFractionDigits:d,maximumFractionDigits:d}).format(n);
const svgEl=(name,attrs,content)=>{const e=document.createElementNS("http://www.w3.org/2000/svg",name);for(const [k,v]of Object.entries(attrs))e.setAttribute(k,v);if(content!=null)e.textContent=content;return e;};
// Card 53: paper equity as a step line (it only moves when a trade closes), with the loss latch drawn on the chart.
function drawEquity(points,latch,start,meta={}){
 const box=$("chart");box.replaceChildren();
 if(!points?.length){box.append(text("p","No equity history yet.","muted"));return;}
 const W=box.clientWidth||800,H=innerWidth<820?200:250,L=56,R=96,T=16,B=28,n=points.length;
 const vals=points.map(p=>p.equity),lo=Math.min(latch-100,...vals),hi=Math.max(start+100,...vals);
 const x=i=>L+(n===1?0:i/(n-1))*(W-L-R),y=v=>T+(1-(v-lo)/(hi-lo))*(H-T-B);
 let d="M"+x(0)+","+y(vals[0]);for(let i=1;i<n;i++)d+="H"+x(i)+"V"+y(vals[i]);
 const svg=svgEl("svg",{viewBox:"0 0 "+W+" "+H,width:"100%",height:H,"aria-hidden":"true"});
 svg.append(svgEl("rect",{class:"eq-band",x:L,y:y(latch),width:W-L-R,height:Math.max(0,H-B-y(latch))}),
  svgEl("line",{class:"eq-latch",x1:L,x2:W-R,y1:y(latch),y2:y(latch)}),svgEl("text",{class:"eq-latch-t",x:W-R+8,y:y(latch)+4},"Loss latch"),
  svgEl("line",{class:"eq-axis",x1:L,x2:W-R,y1:y(start),y2:y(start)}),
  svgEl("text",{class:"eq-axis-t",x:L-8,y:y(start)+4,"text-anchor":"end"},fmt(start,0)),svgEl("text",{class:"eq-axis-t",x:L-8,y:y(latch)+4,"text-anchor":"end"},fmt(latch,0)),
  svgEl("text",{class:"eq-axis-t",x:L,y:H-6},new Date(points[0].date+"T00:00:00Z").toLocaleDateString("en-US",{month:"short",day:"numeric",timeZone:"UTC"})),
  svgEl("text",{class:"eq-axis-t",x:W-R,y:H-6,"text-anchor":"end"},new Date(points[n-1].date+"T00:00:00Z").toLocaleDateString("en-US",{month:"short",day:"numeric",timeZone:"UTC"})),
  svgEl("path",{class:"eq-line",d}),svgEl("circle",{class:"eq-dot",cx:x(n-1),cy:y(vals[n-1]),r:4.5}),
  svgEl("text",{class:"eq-now-t",x:x(n-1)+10,y:y(vals[n-1])+4},fmt(vals[n-1])));
 box.append(svg,chartNote(points,meta));box.setAttribute("aria-label","Paper equity "+fmt(vals[n-1])+", from "+points[0].date+" to "+points[n-1].date+"; loss latch "+fmt(latch,0));
}
// Says what each point is (a daily 00:00 UTC snapshot) and where the ledger currency changed.
function chartNote(points,meta){
 const parts=["Daily 00:00 UTC snapshots"],first=(q)=>points.find(p=>p.quote===q);
 const quotes=[...new Set(points.map(p=>p.quote))];
 if(quotes.length>1){const to=first(quotes[quotes.length-1]);parts.push(quotes[0]+" ledger before "+to.date+", "+quotes[quotes.length-1]+" from "+to.date+" (1 USDT counted as 1 USD)");}
 if(meta.incomplete_days?.length)parts.push(meta.incomplete_days.length+" incomplete day"+(meta.incomplete_days.length===1?"":"s")+" left out");
 return text("p",parts.join(". ")+".","muted chartnote");
}
// Fold label from the live version list, so it never claims everything is rejected.
function foldNote(v){
 // "Awaiting your approval" counts only packages the page can approve: same venue, fee and quote as the running setup.
 const vs=v.versions||[],isPending=x=>x.status==="PASSED"||x.status==="EXPERIMENTAL_PAPER_PENDING";
 const fits=x=>!!x.execution&&!!v.execution&&x.execution.exchange===v.execution.exchange&&x.execution.fee_per_side===v.execution.fee_per_side&&(x.execution.quote_currency||"USD")===(v.execution.quote_currency||"USD");
 const approvable=vs.filter(x=>isPending(x)&&fits(x)).length,oldVenue=vs.filter(x=>isPending(x)&&!fits(x)).length,rejected=vs.filter(x=>x.status==="REJECTED").length;
 const parts=[(v.active_version?"1 running":"none running"),approvable+" awaiting your approval"];
 if(oldVenue)parts.push(oldVenue+" pending on an old venue (cannot run)");
 parts.push(rejected+" rejected");
 $("foldnote").textContent=parts.join(", ");$("foldnote").classList.toggle("attn",approvable>0);
}
// Card 53: research gate verdicts from the evidence pack (read-only /api/verdicts).
function drawVerdicts(g){
 const table=$("verdicts");table.replaceChildren();
 $("gatehead").textContent="Research gate: "+g.passed+" of "+g.total+" passed";
 $("gatenote").textContent=g.trials_counted+" trials counted. "+(g.sealed_trials===0?"The sealed final test is still unopened.":g.sealed_trials==null?"Sealed-test status could not be read.":g.sealed_trials+" sealed-test trial"+(g.sealed_trials===1?"":"s")+" recorded.");
 const failed={t:"t",net_overall:"net after costs",net_folds:"net by fold",kept_net_overall:"net overall",kept_net_folds:"net by fold",sign_overall:"sign",sign_folds:"sign by fold",causal:"leak check"};
 for(const h of g.items){
  const m=h.metric||{},tr=document.createElement("tr");
  const test=m.kind==="t"?"Held-out t "+fmt(m.value)+", needs "+fmt(m.required):m.kind==="net"?"Kept trades net "+fmt(m.value)+" USDT":"See report";
  const note=m.kind==="t"&&m.net_top!=null?"Top third net "+(m.net_top*100).toFixed(1)+"% vs pool "+(m.net_pool*100).toFixed(1)+"% after costs":m.kind==="net"?"Unfiltered "+fmt(m.unfiltered)+" USDT; "+m.trades+" kept trades":"";
  const plain=h.name.replace(/^H\d\s*/,""),id=text("td",h.id,"id"),name=text("td",plain.charAt(0).toUpperCase()+plain.slice(1));name.append(text("span","card "+h.card+" · receipt "+h.receipt,"sub"));
  const t=text("td",test,"test");if(h.failed.length)t.append(text("span","Failed: "+h.failed.map(f=>failed[f]||f).join(", "),"sub"));
  const v=document.createElement("td");v.className="v";v.append(text("span",h.verdict==="PASS"?"Passed":h.verdict==="REJECTED"?"Rejected":h.verdict,"verdict "+h.verdict));
  tr.append(id,name,t,text("td",note,"note"),v);table.append(tr);
 }
}
function render(v){
 quote=v.execution?.quote_currency||"USDT";
 $("brief").replaceChildren(...(v.brief||[]).map(line=>text("p",line)));
 const study=v.staged_study||{},totals=study.validation_totals;
 $("stagedsummary").replaceChildren(text("p","Research status: "+(labels[study.status]||study.status||"not started")+" · "+(study.phase||labels[study.research_status]||study.research_status||"preparing real experiments")),text("p","Training search: "+(study.training_trials||0)+" settings. The main account still needs a specific version approval."));
 if(totals)$("stagedsummary").append(text("p","Independent validation: "+totals.trade_count+" trades, after native fees "+money(totals.engine_profit_usd,study.quote||"USD")+", after stress "+money(totals.net_usd,study.quote||"USD")));

 csrf=v.csrf;$("unlock").classList.add("hidden");$("workspace").classList.remove("hidden");
 const a=v.account||{},r=v.risk||{},obs=v.observation||{},monitorAge=(Date.now()/1000)-(v.monitor?.at||0);
 $("equity").replaceChildren(document.createTextNode(a.equity==null?"—":fmt(a.equity)),text("span",quote));
 const floor=v.loss_floor??4000,gap=a.equity==null?null:a.equity-floor;
 $("latchgap").textContent=gap==null?"Equity unknown":r.loss_pause?"Loss latch engaged at "+fmt(floor,0)+".":fmt(gap)+" above the loss latch.";
 $("latchgap").classList.toggle("warn",!!r.loss_pause||(gap!=null&&gap<200));
 foldNote(v);
 $("risklight").className="light"+(r.loss_pause?" stop":r.manual_pause||r.entry_block?" hold":"");
 $("recoverylight").className="light"+(v.recovery?.current?.status==="READY"?"":" hold");$("equitynote").textContent=a.reconciled?"Reconciled, including position P&L and fees":"Ledger not yet reconciled";
 const rejected=v.experiments.filter(e=>e.status==="REJECTED").length;
 $("experiments").textContent=v.experiments.length+" Freqtrade experiments";$("experimentnote").textContent=rejected+" rejected · "+v.experiments.filter(e=>e.status==="INSUFFICIENT").length+" with insufficient evidence";
 $("risk").textContent=r.loss_pause?"Loss latch engaged":r.manual_pause?"Paused by you":r.entry_block?"Entries limited":"New paper entries allowed";
 $("observation").textContent=labels[v.recovery?.current?.status]||"reconciling";
 $("reboot").textContent="After a lid close the lab reconciles before it continues; 24 h is observation only";
 let notice=monitorAge>90?"The monitor status is stale. Check the run log.":r.loss_pause?"The cumulative loss line was hit. Exit intents are kept; resuming needs your approval.":!v.active_version?"Research is running. No strategy is approved, so the main paper account holds cash. Experimental packages wait for your review and never start on their own.":r.entry_block?"New entries limited: "+r.entry_block:"An approved strategy is paper trading spot. Research and reviews run separately.";
 $("notice").textContent=notice;$("notice").classList.toggle("warn",!!r.loss_pause||monitorAge>90);
 $("updated").textContent=new Date(v.at).toLocaleString("en-US",{timeZone:"America/Chicago"});
 const health=$("health");health.replaceChildren();
 const items=[["Running version",v.active_version?v.active_version.slice(0,16):"No approved version"],["Market data",v.data.status==="VERIFIED"?v.data.start.slice(0,10)+" → "+v.data.end.slice(0,10)+" UTC · "+v.data.complete_days+" complete days"+(v.data.research_eligible?"":" (under the 90-day research minimum)"):v.data.error],["Local model",labels[v.model.status]||v.model.status],["Forecast model",v.ml?.active?"Candidate under validation":(labels[v.ml?.status]||v.ml?.status||"disabled")],["Research process",labels[v.research.status]||"starting"],["Paper execution",v.processes?.trader?.alive?"running":"waiting for automatic recovery"],["Ledger check",a.reconciled?"matches":(a.errors||[]).join("; ")],["Entry limit",r.entry_block||"none"],["Prices and fees",(v.execution?.exchange||"UNKNOWN")+" · market orders "+((v.execution?.fee_per_side||0)*100).toFixed(2)+"% per side; backtests add 0.15% per side of stress"]];
 for(const [k,val]of items)health.append(text("dt",k),text("dd",val));
 const results=$("results");results.replaceChildren();
 if(!v.experiments.length)results.append(text("p","No finished experiments yet.","muted"));
 else{const table=document.createElement("table");const head=document.createElement("tr");for(const h of["Experiment","Result","Validation trades","P&L after cost stress","Conclusion"])head.append(text("th",h));table.append(head);
 for(const x of v.experiments){const tr=document.createElement("tr");const button=text("button",x.id.slice(0,10));button.onclick=async()=>{try{const data=await api("/api/experiments/"+x.id);detail(data);}catch(e){toast(e.message);}};const id=document.createElement("td");id.append(button);tr.append(id);const status=document.createElement("td");status.append(tag(x.status));tr.append(status,text("td",x.trades),text("td",money(x.net_usd,x.quote||"USD")),text("td",(x.recommendation||"to review")+": "+x.reason));table.append(tr);}results.append(table);}
 const versions=$("versions");versions.replaceChildren();
 if(!v.versions.length)versions.append(text("p","No versions waiting for approval.","muted"));
 for(const x of v.versions){const compatible=!!x.execution&&!!v.execution&&x.execution.exchange===v.execution.exchange&&x.execution?.fee_per_side===v.execution?.fee_per_side&&(x.execution?.quote_currency||"USD")===(v.execution?.quote_currency||"USD");const block=document.createElement("div");block.className="row";const info=document.createElement("div");info.append(text("strong",x.spec.template+" · "+x.id.slice(0,12)+(compatible?"":" · old venue, cannot run now")),document.createElement("br"),tag(x.status));const actions=document.createElement("div");
 const evidence=text("button","Report");evidence.onclick=()=>detail({...x.report,...x,research_summary:x.research_summary,execution_rules:x.execution_rules});actions.append(evidence);
 if(x.purpose==="experimental_paper"){block.classList.add("experimental-version");info.classList.add("experimental-info");info.append(text("p","Experimental, not shown to be profitable; original validation verdict: "+x.report.source_status),text("p",x.id,"small"));}
 if(compatible&&x.status==="PASSED"){const approve=text("button","Approve version");approve.onclick=async()=>{try{await api("/api/versions/"+x.id,{action:"approve"});toast("Approved. It switches once the account is flat.");await refresh();}catch(e){toast(e.message);}};actions.append(approve);}
 if(compatible&&x.status==="EXPERIMENTAL_PAPER_PENDING"){const approve=text("button","Approve experimental paper run");approve.dataset.experimentalVersion=x.id;approve.onclick=async()=>{if(!confirm("Approve only this experimental paper package. It is not shown to be profitable, and the original profit screen still rejects it. Version: "+x.id+"; original validation after stress: "+money(x.report.source_report.validation_net_usd,x.source_quote||"USD")+". The persistent 4,000 loss pause stays. With the lid closed, real-time stops cannot run. Approve it?"))return;try{await api("/api/versions/"+x.id,{action:"approve_experimental"});toast("Experimental paper run approved. It switches once the account is flat and reconciled.");await refresh();}catch(e){toast(e.message);}};actions.append(approve);}
 if(!["REJECTED","APPROVED","EXPERIMENTAL_PAPER_APPROVED"].includes(x.status)){const reject=text("button","Reject");reject.onclick=async()=>{try{await api("/api/versions/"+x.id,{action:"reject"});await refresh();}catch(e){toast(e.message);}};actions.append(reject);}
 block.append(info,actions);versions.append(block);}
 $("positions").replaceChildren();if(!a.positions?.length)$("positions").append(text("p","No paper positions.","muted"));for(const p of a.positions||[])$("positions").append(row(p.pair+" · "+p.quantity,money(p.value)+" / unrealized "+money(p.unrealized)));
 $("reports").replaceChildren();for(const name of v.reports){const b=text("button",name);b.onclick=async()=>{try{detail(await api("/api/reports/"+name));}catch(e){toast(e.message);}};$("reports").append(b);}
 const jobs=$("jobs");jobs.replaceChildren();const summary=v.task_summary;
 if(summary){const c=summary.counts;jobs.append(text("p","All task records "+summary.total+" · waiting for data "+(c.WAITING_DATA||0)+" · waiting for budget "+(c.WAITING_BUDGET||0)+" · reason to check "+(c.WAITING_UNKNOWN||0)+" · failed "+(c.FAILED||0),"muted"));}
 jobs.append(text("p","Showing the latest "+Math.min(v.jobs.length,8)+" records.","small"));
 for(const j of v.jobs.slice(0,8)){const info=text("div","");info.style.minWidth="0";info.style.overflowWrap="anywhere";info.append(text("span",j.kind+" · "+j.id.slice(0,30)));if(j.wait_reason)info.append(text("p",j.wait_reason,"small"));const item=row(info,tag(j.display_status||j.status));item.style.alignItems="flex-start";jobs.append(item);}
 const timing=$("timing");timing.replaceChildren();
 const recovery=v.recovery||{},current=recovery.current||{};
 timing.append(row("Current workflow",current.status==="READY"?(v.active_version?(v.execution_purpose==="experimental_paper"?"Experimental paper run; not shown to be profitable":"Approved version paper trading"):"Infrastructure reconciled; waiting for a strategy approval"):"Reconciling; new entries stopped"));
 timing.append(row("Observed healthy time so far",recovery.observed_healthy_hours==null?"insufficient evidence":recovery.observed_healthy_hours.toFixed(2)+" h (across versions, observation only)"));
 timing.append(row("Sleep confirmed on this recovery path",recovery.confirmed_resume_sleep_seconds==null?"no real event yet":recovery.confirmed_resume_sleep_seconds.toFixed(1)+" s"));
 timing.append(row("Wake to reconciled",current.wake_to_ready_seconds==null?"to measure at a natural wake":current.wake_to_ready_seconds.toFixed(2)+" s"));
 timing.append(row("First market connection to recovered",current.network_to_ready_seconds==null?"not checked yet":current.network_to_ready_seconds.toFixed(2)+" s"));
 timing.append(row("Online fault observed",recovery.observed_online_fault_seconds==null?"insufficient evidence":recovery.observed_online_fault_seconds.toFixed(1)+" s (with market connectivity evidence)"));
 const mobile=text("button","Mobile recovery evidence");mobile.onclick=()=>detail(recovery);timing.append(mobile);
 if(v.execution_purpose==="experimental_paper")$("notice").textContent+=" · Experimental paper run; not shown to be profitable";
 timing.append(text("h3","Historical acceptance records (no longer gate the workflow)"));
 timing.append(row("Old-protocol acceptance",labels[obs.status]||obs.status),row("Original observation run",obs.run_id||"original v1"));
 if(obs.protocol===3){
  const a=obs.recovery||{},b=obs.stability||{};
  timing.append(row("A · Reboot recovery",a.status==="PASSED"?"passed · "+a.after_login_recovery_seconds+" s / 120 s":"evidence to verify"));
  timing.append(row("B · Continuous stable run",obs.evidence_errors?.length?"The old compatibility protocol does not apply to this version; the original result is kept":(b.continuous_hours||0).toFixed(2)+" / 24 h · "+(b.status==="PASSED"?"passed":labels[b.status]||b.status)));
  timing.append(row("Healthy time in this run",obs.evidence_errors?.length?"See the raw history (not reset)":(b.historical_active_hours||0).toFixed(2)+" h · old records kept in full"));
  if(b.window_started_at)timing.append(row("Current continuous window start",new Date(b.window_started_at).toLocaleString("en-US",{timeZone:"America/Chicago"})));
  const evidence=text("button","Independent acceptance evidence and interruptions");evidence.onclick=()=>detail(obs);timing.append(evidence);
 }
 else timing.append(row("Effective healthy run",(obs.observed_active_hours||0).toFixed(2)+" / 24 h"));
 timing.append(row("Offline before login",obs.pre_login_offline_seconds==null?"waiting for timing evidence":obs.pre_login_offline_seconds+" s (estimated from the last sample)"),row("Full recovery after login",obs.after_login_recovery_seconds==null?"waiting for timing evidence":obs.after_login_recovery_seconds+" s"));
 if(obs.timing_errors?.length||obs.unexplained_gaps_seconds?.length||obs.clock_errors?.length){const b=text("button","Why it did not pass");b.onclick=()=>detail(obs);timing.append(b);}
 const phase=v.startup?.phases||{},created=v.startup?.process_at;
 for(const [name,key] of [["Process start to imports ready","imports_ready"],["Process start to database ready","database_ready"],["Process start to page responding","page_ready"],["Process start to fully ready","full_ready"]])timing.append(row(name,created&&phase[key]?Math.max(0,phase[key].at-created).toFixed(2)+" s":"not ready yet"));
 for(const old of obs.history||[]){const b=text("button",old.run_id+(old.archived?" · archived":" · current"));b.onclick=async()=>{try{detail(await api("/api/observations/"+old.run_id));}catch(e){toast(e.message);}};timing.append(b);}
 const res=v.resources;$("resources").replaceChildren(row("CPU (whole Mac)",(res.cpu_percent??"—")+"%"),row("Free memory",(res.available_memory_gib??"—")+" GiB"),row("Free disk",(res.disk_free_gib??"—")+" GiB"));
 $("ideas").replaceChildren();for(const idea of v.ideas.slice(0,4)){const b=text("button",idea.text.slice(0,60));b.onclick=async()=>{try{detail(await api("/api/ideas/"+idea.id));}catch(e){toast(e.message);}};$("ideas").append(row(b,tag(idea.status)));}
 $("events").replaceChildren();for(const e of v.events.slice(0,8)){const b=text("button","Details");b.onclick=()=>detail(JSON.parse(e.detail));$("events").append(row(new Date(e.at*1000).toLocaleTimeString("en-US",{timeZone:"America/Chicago"})+" · "+e.kind,b));}
 const budget=v.trial_budget;
 $("footer").textContent="Data stored in UTC; times shown in Chicago. "+(budget?"Trial budget for UTC "+budget.day+": "+(budget.recorded?budget.used+"/"+budget.limit:"none used today, limit "+budget.limit):"Today's trial budget not checked yet");
}
// The first screen's two read-only feeds fail on their own: a missing feed never hides the rest of the page.
async function firstScreen(v){
 try{const eq=await api("/api/equity");if(eq.error)throw new Error(eq.error);lastEquity=[eq.points,v.loss_floor??4000,v.initial_equity??5000,eq];drawEquity(...lastEquity);}
 catch(e){lastEquity=null;$("chart").replaceChildren(text("p","Equity history unavailable: "+e.message,"muted"));}
 try{drawVerdicts(await api("/api/verdicts"));}
 catch(e){$("gatenote").textContent="Gate verdicts unavailable: "+e.message;}
}
async function refresh(){try{const v=await api("/api/state");render(v);await firstScreen(v);}catch(e){if(e.status===401){session="";sessionStorage.removeItem("lab_session");$("workspace").classList.add("hidden");$("unlock").classList.remove("hidden");}else{$("notice").textContent="Connection lost. The lab recovers on its own; double-click Trading Lab.app to reconnect. The last reading stays on screen.";$("notice").classList.add("warn");toast(e.message);}}}
document.querySelectorAll("[data-action]").forEach(b=>b.addEventListener("click",async()=>{const action=b.dataset.action;if(action==="liquidate"&&!confirm("Cancel pending paper orders, close all paper positions and pause new entries?"))return;b.disabled=true;try{await api("/api/control",{action});toast("Control saved");await refresh();}catch(e){toast(e.message);}finally{b.disabled=false;}}));
$("ideaform").addEventListener("submit",async e=>{e.preventDefault();try{await api("/api/ideas",{text:$("idea").value});$("idea").value="";toast("Idea added to the research queue");await refresh();}catch(error){toast(error.message);}});
$("research").addEventListener("click",async()=>{try{await api("/api/research",{});toast("Research round scheduled (still within the daily budget)");await refresh();}catch(e){toast(e.message);}});
$("close").addEventListener("click",()=>$("detail").close());
$("costs").addEventListener("click",async()=>{try{detail(await api("/api/costs"));}catch(e){toast(e.message);}});
$("tasks").addEventListener("click",async()=>{try{detail((await api("/api/tasks")).markdown);}catch(e){toast(e.message);}});
(async()=>{const token=new URLSearchParams(location.hash.slice(1)).get("pair");if(location.hash)history.replaceState(null,"","/");if(token){try{const r=await fetch("/api/session",{method:"POST",credentials:"omit",headers:{"X-Lab-Token":token}});if(!r.ok)throw new Error("This connection link has expired. Double-click Trading Lab.app again.");session=(await r.json()).session;sessionStorage.setItem("lab_session",session);}catch(e){toast(e.message);}}await refresh();setInterval(refresh,10000);})();

$("staged").onclick=async()=>{try{detail(await api("/api/staged"));}catch(e){toast(e.message);}};
addEventListener("resize",()=>{if(lastEquity)drawEquity(...lastEquity);});
