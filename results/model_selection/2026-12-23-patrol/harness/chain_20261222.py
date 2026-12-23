#!/usr/bin/env python3
import subprocess, time, json, os, shutil, sys, urllib.request
sys.argv=[sys.argv[0],"A"]
ns={"__name__":"lib"}
exec(open('driver2_20261222.py').read().replace("\nmain()\n","\n"),ns)
OUT, INI, M = ns["OUT"], ns["INI"], ns["M"]; BAK=INI+".bak-20261222-010838"
def prog(msg):
    ns["log"](msg)
    open(OUT+"/PROGRESS-20261222.md","a").write(f"- {time.strftime('%F %H:%M')} UTC: {msg}\n")
def verify():
    r=ns["chat"]("qwen3.5:4b",{"messages":[{"role":"user","content":"Say OK."}],"max_tokens":5})
    return r.get("model"), r.get("error"), ns["sha"](INI)==ns["sha"](BAK)
def load(n): return json.load(open(f"{OUT}/{n}.20261222.json"))
def stats(c):
    u=[load(f"{c}.{l}") for l in ("en","pt")]; p=[r for d in u for r in d["patrol"]]
    return {"unit":sum(d["unit"]["score"] for d in u)/2,"recall":sum(r["recall"] for r in p)/len(p),
            "invalid":sum(d["unit"]["invalid_calls"] for d in u)+sum(r["stats"]["invalid"] for r in p),
            "fp":sum(len(r["false_positive_findings"]) for r in p)}
try:
    while subprocess.run("systemctl is-active -q bench-20261222",shell=True).returncode==0: time.sleep(60)
    done="ALLDONE" in open(OUT+"/driver_20261222.log").read()
    prog(f"round one unit ended, ALLDONE={done}")
    if not done: raise SystemExit("round one did not finish: restoring, no round two")
    if not os.path.exists(OUT+"/e2bnomtp.perf.20261222.json"):
        base=open(BAK).read()
        ns["preset"](base,"e2bnomtp","gemma-4-E2B-it-IQ4_XS.gguf",""); ns["restart"]()
        subprocess.run("python3 -u driver_20261222.py e2bnomtp",shell=True)
    shutil.copyfile(BAK,INI); ns["restart"]()
    prog(f"round one restored, verify (model, error, ini identical)={verify()}")
    a,b=stats("qwenA"),stats("qwenB")
    better="B" if (b["recall"],b["unit"])>(a["recall"],a["unit"]) else "A"
    prog(f"control A={a} B={b} better={better}")
    for c,f in (("spark","Sharp-Spark-X2.6-4B-Q4_K_XL.gguf"),("e4b","gemma-4-E4B-it-qat-UD-Q4_K_XL.gguf")):
        p=f"{M}/{f}"
        if not os.path.exists(p): continue
        s=stats(c)
        meets=s["recall"]>=a["recall"]+0.15 and s["unit"]>=0.93 and s["invalid"]==0 and s["fp"]<=1
        ahead=s["recall"]>a["recall"] and s["unit"]>=a["unit"]
        prog(f"{c}={s} meets={meets} ahead={ahead}")
        if not (meets or ahead):
            h=ns["sha"](p); os.remove(p); prog(f"DELETED session download {f} sha256={h} (results kept in bench-out)")
    prog(f"round two start (NeoHorse/Qwen2B sampling = control {better})")
    subprocess.run(f"python3 -u driver2_20261222.py {better}",shell=True)
    prog(f"round two ended, verify={verify()}")
finally:
    if ns["sha"](INI)!=ns["sha"](BAK):
        shutil.copyfile(BAK,INI); ns["restart"](); prog(f"restored ini in finally, verify={verify()}")
    prog("chain ended")
