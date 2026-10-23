"""Headless Chrome QA with exact viewport metrics; uses a private temporary profile."""
import atexit
import base64
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.request import ProxyHandler,build_opener
import uuid

from websockets.sync.client import connect

ROOT=Path(__file__).resolve().parents[1]
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
opener=build_opener(ProxyHandler({}))
key=(ROOT/"state/auth.key").read_text().strip()
results=[]
timings=[]
complete=False
(ROOT/"reports/ui-check.json").write_text(json.dumps({"status":"RUNNING","started_at":time.time()}))
def persist():
    passed=complete and all(r["ready"] and r["report_dialog"] and r["no_horizontal_overflow"] and r["timing_present"] and r["history_dialog"] and r["human_summary"] and r["isolated_idea_detail"] and r["dialog_no_overflow"] and r["independent_acceptance"] for r in results)
    (ROOT/"reports/ui-check.json").write_text(json.dumps({"status":"PASSED" if passed else "FAILED", "results":results,"timings":timings},ensure_ascii=False,indent=2))
atexit.register(persist)
for name,width,height,mobile in (("desktop",1440,1100,False),("mobile",390,844,True)):
    profile=ROOT/".local"/("chrome-cdp-"+uuid.uuid4().hex[:8])
    profile.mkdir()
    args=[CHROME,"--headless=new","--no-first-run","--no-default-browser-check",
          "--disable-background-networking","--disable-component-update","--disable-extensions",
          "--disable-sync","--remote-debugging-address=127.0.0.1","--remote-debugging-port=0",
          "--user-data-dir="+str(profile),"about:blank"]
    with (profile/"chrome.log").open("w") as log:
        proc=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            marker=profile/"DevToolsActivePort"
            for _ in range(100):
                if marker.exists():break
                if proc.poll() is not None:raise RuntimeError("QA Chrome exited")
                time.sleep(.1)
            port=int(marker.read_text().splitlines()[0])
            with opener.open(f"http://127.0.0.1:{port}/json/list",timeout=5) as response:
                pages=json.load(response)
            target=next(p for p in pages if p["type"]=="page")
            with connect(target["webSocketDebuggerUrl"],open_timeout=5,max_size=10000000) as ws:
                sequence=0
                def call(method,params=None):
                    global sequence
                    started=time.monotonic()
                    sequence+=1;identity=sequence
                    ws.send(json.dumps({"id":identity,"method":method,"params":params or {}}))
                    while True:
                        response=json.loads(ws.recv(timeout=30))
                        if response.get("id")==identity:
                            if "error" in response:raise RuntimeError(str(response["error"]))
                            timings.append({"view":name,"method":method,"seconds":round(time.monotonic()-started,3)})
                            return response.get("result",{})
                def evaluate(expression):
                    value=call("Runtime.evaluate",{"expression":expression,"returnByValue":True})
                    if "exceptionDetails" in value:raise RuntimeError(str(value["exceptionDetails"])[:500])
                    return value["result"].get("value")
                call("Emulation.setDeviceMetricsOverride",{"width":width,"height":height,"deviceScaleFactor":1,"mobile":mobile})
                call("Page.navigate",{"url":"http://127.0.0.1:8795/#"+key})
                ready=False
                for _ in range(100):
                    ready=evaluate("Boolean(document.getElementById('workspace') && !document.getElementById('workspace').classList.contains('hidden') && document.getElementById('equity').textContent.includes('$'))")
                    if ready:break
                    time.sleep(.1)
                metrics=evaluate("({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,bodyWidth:document.body.getBoundingClientRect().width,equity:document.getElementById('equity')?.textContent})")
                capture=call("Page.captureScreenshot",{"format":"png","captureBeyondViewport":False})
                screenshot=ROOT/"reports"/("ui-"+name+".png")
                screenshot.write_bytes(base64.b64decode(capture["data"]))
                history=False
                if evaluate("Boolean(Array.from(document.querySelectorAll('#timing button')).find(b=>b.textContent.includes('r0001')))"):
                    evaluate("Array.from(document.querySelectorAll('#timing button')).find(b=>b.textContent.includes('r0001')).click()")
                    for _ in range(50):
                        history=evaluate("Boolean(document.getElementById('detail')?.open && document.getElementById('detailtext').textContent.includes('1237.8') && JSON.parse(document.getElementById('detailtext').textContent).archived)")
                        if history:break
                        time.sleep(.1)
                    evaluate("document.getElementById('close').click()")
                clicked=evaluate("Boolean(document.querySelector('#results button') && (document.querySelector('#results button').click(),true))")
                detail=False
                if clicked:
                    for _ in range(50):
                        detail=evaluate("Boolean(document.getElementById('detail')?.open && Boolean(JSON.parse(document.getElementById('detailtext').textContent).status))")
                        if detail:break
                        time.sleep(.1)
                human=evaluate("Boolean(document.getElementById('detailbrief')?.textContent.includes('证据不足') || document.getElementById('detailbrief')?.textContent.includes('放弃当前配置'))")
                evaluate("document.getElementById('close').click()")
                probe=json.loads((ROOT/"reports/research-v3-latest.json").read_text())
                assert probe["passed"]
                isolated={"research_summary":probe["summary"],"research_trace":probe["trace"]}
                evaluate("detail("+json.dumps(isolated)+")")
                idea_detail=evaluate("Boolean(document.getElementById('detailbrief').textContent.includes('模型假设（待验证）') && document.getElementById('detailbrief').textContent.includes('实际入场：') && document.getElementById('detailbrief').textContent.includes('复用已有实验'))")
                dialog_fits=evaluate("document.getElementById('detail').scrollWidth<=document.getElementById('detail').clientWidth+1")
                capture=call("Page.captureScreenshot",{"format":"png","captureBeyondViewport":False})
                (ROOT/"reports"/("ui-research-"+name+".png")).write_bytes(base64.b64decode(capture["data"]))
                timing=evaluate("Boolean(document.getElementById('timing')?.textContent.includes('完整就绪'))")
                independent=evaluate("Boolean(document.getElementById('timing')?.textContent.includes('A · 重启恢复已通过 · 70.394') && document.getElementById('timing').textContent.includes('B · 连续稳定运行') && document.getElementById('timing').textContent.includes('旧记录完整保留') && document.getElementById('reboot').textContent.includes('无需再次重启'))")
                result={"independent_acceptance":independent,"view":name,"ready":ready,"metrics":metrics,"report_dialog":detail,"timing_present":timing,"history_dialog":history,
                        "human_summary":human,"isolated_idea_detail":idea_detail,"dialog_no_overflow":dialog_fits,
                        "idea_scope":"Isolated engineering receipt rendered; no production idea submitted",
                        "no_horizontal_overflow":metrics["scrollWidth"]<=width+1,"screenshot":str(screenshot)}
                results.append(result)
        finally:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=5)
complete=True
persist()
print(json.dumps(results,ensure_ascii=False,indent=2))
if not all(r["ready"] and r["report_dialog"] and r["no_horizontal_overflow"] and r["timing_present"] and r["history_dialog"] and r["human_summary"] and r["isolated_idea_detail"] and r["dialog_no_overflow"] and r["independent_acceptance"] for r in results):
    raise SystemExit(1)
