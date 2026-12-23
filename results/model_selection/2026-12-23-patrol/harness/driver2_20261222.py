#!/usr/bin/env python3
"""Round two driver. Args: better_control_sampling(A|B). Restores models.ini on exit."""
import subprocess, time, json, sys, os, shutil, hashlib, threading, urllib.request, signal
OUT="bench-out"; M="models"; INI="models.ini"
CG='/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice/llama-server.service'
HF="https://huggingface.co/"
S=lambda t,p,k=None:["--temp",str(t),"--top-p",str(p)]+(["--top-k",str(k)] if k else [])
BETTER={"A":S(0.7,0.8,20),"B":S(1.0,0.95,20)}[sys.argv[1]]
# key, file, source, sha256, size, preset extra, sampling
R=[
 ("lfm3","LFM3-1.7B-QAD-Q4_0.gguf",HF+"LiquidAI/LFM3-1.7B-GGUF/resolve/main/LFM3-1.7B-QAD-Q4_0.gguf","43a7d09a0e9cba91b63eb7052488b9564569bddfd65754d2e426465e572a7452",1049615680,"repeat-penalty = 1.1\n",["--temp","0.1","--top-k","50"]),
 ("lfm25","LFM2.5-2.6B-QAD-Q4_0.gguf","LFM2.5-2.6B-QAD-Q4_0.gguf","a247afd6414918eac8e520a9e6137dc271235461ecbe1180462221d5b8d40b03",1593894944,"repeat-penalty = 1.1\n",["--temp","0.1","--top-k","50"]),
 ("granite","granite-4.2-3b-Q4_K_M.gguf",None,"e0406663965846ae22a403456eb826ccce5f450840491f71952f18a7cb78e7d5",2244011552,"",S(1.0,0.95)),
 ("spark17","Spark-X2.6-1.7B-Q4_K_M.gguf",HF+"XHToken/Spark-X2.6-1.7B-GGUF/resolve/main/Spark-X2.6-1.7B-Q4_K_M.gguf","7abd9859c10924be3c583945456fa9b25d0569484876105a7b7376f7938fffb7",1768720512,"",S(1.0,0.95)),
 ("neohorse","NeoHorse-1-4B-Q4_K_M.gguf",HF+"TokenRhythm/NeoHorse-1-4B-GGUF/resolve/main/NeoHorse-1-4B-Q4_K_M.gguf","7da8ac6219b0aaa21b58cb26c1ec6826b478449215a3b0448742e1cda60fa2b4",2708804352,"",BETTER),
 ("qwen2b","Qwen_Qwen3.5-2B-Q4_K_M.gguf",HF+"bartowski/Qwen_Qwen3.5-2B-GGUF/resolve/main/Qwen_Qwen3.5-2B-Q4_K_M.gguf","57a1085840f497d764a7fc5d346922dbde961efb54cc792ea81d694fd846a1d8",None,"",BETTER),
 ("s5","S5-nano-Q4_K_M.gguf",None,"c7040c0770c427d06eb22643e41f061a1bc30e267f07dbcad5a9861b4564003b",2783446688,"",S(0.7,0.8,20)),
 ("tucano","Tucano3-4B-Instruct-Q4_K_M.gguf",HF+"Polygl0t/Tucano3-4B-Instruct-GGUF/resolve/main/models-4B-Q4_K_M.gguf","667fbd3b8c48ec74248b57f664303e28f43ddad3b14d1d69f997790154de6d42",2283006592,"",S(0.6,0.95,20)),
]
KEEP_FOR_SUMMARY={"lfm3","tucano"}
def log(*a): print(time.strftime("%T"),*a,flush=True)
def st():
    d=json.load(open('state.json')); return d['state'],d['session'],d['active_requests']
def idle():
    while True:
        s=st()
        if s[0]=="production" and s[1] is None and s[2]==0 and not 41<=time.localtime().tm_min<=51: return
        time.sleep(15)
def restart():
    idle(); subprocess.run("systemctl --user -M user@ restart llama-server",shell=True,check=True); time.sleep(8)
def mem():
    s=dict(l.split() for l in open(CG+'/memory.stat'))
    return {"cur":int(open(CG+'/memory.current').read())>>20,"anon":int(s['anon'])>>20,"pgmajfault":int(s['pgmajfault']),"psi":open(CG+'/memory.pressure').read().split('\n')[:2]}
def vram(): return int(subprocess.run("nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits",shell=True,capture_output=True,text=True).stdout.strip())
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<22),b''): h.update(b)
    return h.hexdigest()
def chat(model,body):
    body={"model":model,**body}
    try: return json.load(urllib.request.urlopen(urllib.request.Request("http://localhost:11436/v1/chat/completions",json.dumps(body).encode(),{"Content-Type":"application/json"}),timeout=900))
    except urllib.error.HTTPError as e: return {"error":f"HTTP {e.code} "+e.read()[:300].decode('utf-8','replace')}
    except Exception as e: return {"error":repr(e)}
def bench(key,tag,variant,samp,suites,extra):
    name=f"{key}.{tag}.20261222"; path=f"{OUT}/{name}.json"
    if os.path.exists(path) and json.load(open(path)).get("finished"): log("skip complete",name); return json.load(open(path))
    while st()[:2]!=("production",None): time.sleep(120)
    cmd=["python3","bench_20261222.py","--variant",variant,"--out",path,"--max-ctx","32768","--max-turns","12","--suites",suites]+samp+extra
    if "--kwargs" not in cmd: cmd+=["--kwargs",'{"enable_thinking": false}']
    peak=[0]; stop=threading.Event(); m0=mem()
    def mon():
        while not stop.wait(4): peak[0]=max(peak[0],vram())
    th=threading.Thread(target=mon); th.start(); log("START",name); t=time.time()
    p=subprocess.run(cmd,capture_output=True,text=True); stop.set(); th.join()
    json.dump({"cmd":cmd,"secs":round(time.time()-t,1),"vram_sampled_peak_mib":peak[0],"mem_before":m0,"mem_after":mem(),"rc":p.returncode},open(f"{OUT}/{name}.sys.json","w"),indent=1)
    log("END",name,f"{time.time()-t:.0f}s rc={p.returncode} vram={peak[0]}",(p.stdout+p.stderr)[-200:].replace("\n"," "))
    return json.load(open(path))
def preset(base,key,f,extra):
    open(INI,'r+').truncate(0); open(INI,'w').write(base.split('[candidate-slot-1]')[0]+f"[candidate-slot-1]\nmodel = /models/{f}\nn-gpu-layers = 99\nctx-size = 32768\n{extra}")
def quality(key,variant,samp,tag_suffix,extra):
    res={l:bench(key,f"{l}{tag_suffix}",variant,samp,"unit",["--reps","3","--lang",l]+extra)["unit"] for l in ("en","pt")}
    bad=sum(u["invalid_calls"]+sum(not r["ok"] for r in u["rows"]) for u in res.values())
    scores={l:u["score"] for l,u in res.items()}
    stopped = all(v<0.80 for v in scores.values()) or bad>4
    log("UNIT",key+tag_suffix,scores,"invalid+failed",bad,"STOP" if stopped else "continue")
    json.dump({"scores":scores,"invalid_plus_failed":bad,"stopped":stopped},open(f"{OUT}/{key}{tag_suffix}.rule.20261222.json","w"))
    if not stopped:
        for l in ("en","pt"): bench(key,f"patrol-{l}{tag_suffix}",variant,samp,"patrol",["--patrol-runs","5","--lang",l]+extra)
def main():
    bak=INI+".bak-20261222-round2-"+time.strftime("%H%M%S"); shutil.copy2(INI+".bak-20261222-010838",bak)
    base=open(bak).read().replace("ctx-size = 32768\nmodel-draft","ctx-size = 32768\nmodel-draft")
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(1))
    try:
        # drift check: control, production preset
        for l in ("en","pt"): bench("qwenA-r2",l,"=qwen3.5:4b",S(0.7,0.8,20),"unit",["--reps","3","--lang",l])
        bench("qwenA-r2","patrol-en","=qwen3.5:4b",S(0.7,0.8,20),"patrol",["--patrol-runs","5","--lang","en"])
        for key,f,src,want,size,extra,samp in R:
            try:
                p=f"{M}/{f}"; made=False
                if not os.path.exists(p):
                    if src is None: log("SKIP",key,"file missing"); continue
                    need=size or 1400000000
                    if shutil.disk_usage(M).free-need < 1<<30: log("SKIP",key,"disk",shutil.disk_usage(M).free); continue
                    log("FETCH",key)
                    if src.startswith("/"): shutil.copyfile(src,p+".part")
                    else: subprocess.run(["curl","-sSL","--fail","--retry","3","-C","-","-o",p+".part",src],check=True)
                    got=sha(p+".part")
                    if got!=want: log("SKIP",key,"SHA mismatch",got); os.remove(p+".part"); continue
                    os.rename(p+".part",p); shutil.chown(p,"user","user"); made=True
                else:
                    got=sha(p)
                    if got!=want: log("SKIP",key,"SHA mismatch",got); continue
                    made = bool(src)
                log("SHA_OK",key,os.path.getsize(p))
                # smoke, verbose log
                preset(base,key,f,extra+"log-verbosity = 4\n"); restart()
                since=time.strftime('%F %T'); t=time.time()
                tool=[{"type":"function","function":{"name":"get_storage_status","description":"Storage usage","parameters":{"type":"object","properties":{"storage":{"type":"string"}},"required":["storage"]}}}]
                r=chat("bench:candidate-slot-1",{"messages":[{"role":"user","content":"How full is the local-lvm storage?"}],"tools":tool,"max_tokens":600,"temperature":0.1,"chat_template_kwargs":{"enable_thinking":False}})
                lg=subprocess.run(f"journalctl _SYSTEMD_USER_UNIT=llama-server.service --since '{since}' --no-pager -o cat | grep -E 'general.architecture|file type|offloaded|model buffer|llama_kv_cache: size|n_ctx  |error|failed| E ' | cut -c1-220 | head -30",shell=True,capture_output=True,text=True).stdout
                json.dump({"response":r,"load_and_answer_secs":round(time.time()-t,1),"vram_mib":vram(),"mem":mem(),"log":lg},open(f"{OUT}/{key}.smoke.20261222.json","w"),indent=1)
                if "choices" not in r: log("SKIP",key,"load/parse failure",r.get("error","")[:200]);
                else:
                    log("SMOKE",key,"calls",len(r["choices"][0]["message"].get("tool_calls") or []),"vram",vram())
                    preset(base,key,f,extra); restart()
                    bench(key,"perf","bench" and "candidate-slot-1",samp,"perf",["--sizes","2000,8000,16000"])
                    quality(key,"candidate-slot-1",samp,"",[])
                    if key=="lfm3": quality(key,"candidate-slot-1",samp,"-think",["--kwargs",'{"enable_thinking": true}',"--gen-mult","4","--reasoning-back"])
                if made and key not in KEEP_FOR_SUMMARY:
                    log("DELETE downloaded",f); os.remove(p)
            except Exception as e: log("ERROR",key,repr(e))
    finally:
        shutil.copyfile(INI+".bak-20261222-010838",INI)
        try: restart(); r=chat("qwen3.5:4b",{"messages":[{"role":"user","content":"Say OK."}],"max_tokens":5}); log("RESTORED",r.get("model"),r.get("error"))
        except Exception as e: log("RESTORE CHECK FAILED",repr(e))
    log("ALLDONE2")
main()
