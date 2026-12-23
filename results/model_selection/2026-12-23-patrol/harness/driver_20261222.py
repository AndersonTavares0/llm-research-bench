#!/usr/bin/env python3
import subprocess, time, json, sys, threading
OUT="bench-out"; CG='/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice/llama-server.service'
NOTHINK=["--kwargs",'{"enable_thinking": false}']
CFG={"qwenA":("=qwen3.5:4b",["--temp","0.7","--top-p","0.8","--top-k","20"]),
     "qwenB":("=qwen3.5:4b",["--temp","1.0","--top-p","0.95","--top-k","20"]),
     "spark":("candidate-slot-1",["--temp","1.0","--top-p","0.95"]),
     "e4b":("candidate-slot-2",["--temp","1.0","--top-p","0.95","--top-k","64"]),
     "e2b":("=gemma4:e2b",["--temp","1.0","--top-p","0.95","--top-k","64"])}
def st():
    d=json.load(open('state.json')); return d['state'],d['session']
def mem():
    s=dict(l.split() for l in open(CG+'/memory.stat'))
    return {"cur":int(open(CG+'/memory.current').read())>>20,"anon":int(s['anon'])>>20,"pgmajfault":int(s['pgmajfault']),"psi":open(CG+'/memory.pressure').read().split('\n')[:2]}
def vram():
    return int(subprocess.run("nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits",shell=True,capture_output=True,text=True).stdout.strip())
def run(cfg,tag,extra):
    v,samp=CFG.get(cfg,("candidate-slot-1",["--temp","1.0","--top-p","0.95","--top-k","64"]))
    name=f"{cfg}.{tag}.20261222"; path=f"{OUT}/{name}.json"
    while st()!=("production",None): print(time.strftime("%T"),"lab busy, waiting",flush=True); time.sleep(120)
    cmd=["python3","bench_20261222.py","--variant",v,"--out",path,"--max-ctx","32768","--max-turns","12"]+samp+NOTHINK+extra
    peak=[0]; stop=threading.Event(); m0=mem()
    def mon():
        while not stop.wait(4): peak[0]=max(peak[0],vram())
    th=threading.Thread(target=mon); th.start()
    print(time.strftime("%T"),"START",name,flush=True); t=time.time()
    p=subprocess.run(cmd,capture_output=True,text=True)
    stop.set(); th.join()
    m1=mem()
    json.dump({"cmd":cmd,"secs":round(time.time()-t,1),"vram_sampled_peak_mib":peak[0],"mem_before":m0,"mem_after":m1,"rc":p.returncode},open(f"{OUT}/{name}.sys.json","w"),indent=1)
    print(time.strftime("%T"),"END",name,f"{time.time()-t:.0f}s rc={p.returncode} vram={peak[0]}",(p.stdout+p.stderr)[-200:].replace("\n"," "),flush=True)
quality=["--suites","unit,patrol","--reps","3","--patrol-runs","5"]
perf=["--suites","perf","--sizes","2000,8000,16000"]
for c in (sys.argv[1:] or list(CFG)):
    if c=="e2bnomtp": run(c,"perf",perf); continue
    if c!="qwenB": run(c,"perf",perf)
    for lang in ("en","pt"): run(c,lang,quality+["--lang",lang])
print("ALLDONE",flush=True)
