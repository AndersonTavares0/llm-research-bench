#!/usr/bin/env python3
"""python analyze.py RESULTS_DIR : per-configuration summary and paired comparisons (stdlib only). Writes summary.json."""
import json, sys, pathlib, random, itertools, statistics as st
SEED, B = 20261222, 20000
R = pathlib.Path(sys.argv[1])
def load(n):
    p = R / f"{n}.20261222.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

def config(key, suffix=""):
    o = {"unit": {}, "cases": {}, "seeds": {}, "recall": {}, "patrol_runs": 0, "invalid": 0, "failed_requests": 0, "fp": 0, "resolved_stale": 0, "final_fail": 0}
    secs, tps, vram, faults = [], [], [], []
    for lang in ("en", "pt"):
        d = load(f"{key}.{lang}{suffix}")
        pd = load(f"{key}.patrol-{lang}{suffix}") or d
        for tag in (f"{lang}{suffix}", f"patrol-{lang}{suffix}"):
            q = R / f"{key}.{tag}.20261222.sys.json"
            x = json.loads(q.read_text(encoding="utf-8")) if q.exists() else None
            if x:
                vram.append(x["vram_sampled_peak_mib"]); faults.append(x["mem_after"]["pgmajfault"] - x["mem_before"]["pgmajfault"])
        if d and "unit" in d:
            u = d["unit"]; o["unit"][lang] = u["score"]; o["invalid"] += u["invalid_calls"]
            o["failed_requests"] += sum(not r["ok"] for r in u["rows"])
            for r in u["rows"]:
                o["cases"].setdefault(r["case"], []).append(r["score"])
                if r["ok"]:
                    secs.append(r["secs"]); t = r["timings"].get("predicted_per_second")
                    if t: tps.append(t)
        if pd and pd.get("patrol"):
            runs = pd["patrol"]; o["patrol_runs"] += len(runs); o["recall"][lang] = sum(r["recall"] for r in runs) / len(runs)
            for r in runs:
                o["seeds"].setdefault(r["seed"], []).append(r["recall"])
                o["invalid"] += r["stats"]["invalid"]; o["failed_requests"] += r["stats"]["failed_requests"]
                o["fp"] += len(r["false_positive_findings"]); o["resolved_stale"] += r["resolved_stale"]; o["final_fail"] += not r["final_ok"]
    if not o["cases"]: return None
    o["cases"] = {k: sum(v) / len(v) for k, v in o["cases"].items()}
    o["seeds"] = {k: sum(v) / len(v) for k, v in o["seeds"].items()}
    o["unit_pooled"] = sum(o["cases"].values()) / len(o["cases"])
    o["recall_pooled"] = sum(o["seeds"].values()) / len(o["seeds"]) if o["seeds"] else None
    o["p50_s"] = round(st.median(secs), 2) if secs else None
    o["unit_tok_s"] = round(st.median(tps), 1) if tps else None
    o["vram_mib"] = max(vram) if vram else None
    o["major_faults"] = sum(faults) if faults else None
    p = load(f"{key}.perf")
    if p:
        o["load_s"] = p.get("load_secs"); o["perf"] = [{k: r.get(k) for k in ("target", "prompt_n", "prompt_per_second", "predicted_per_second")} for r in p.get("perf", [])]
    return o

def paired(a, b):
    keys = sorted(set(a) & set(b)); d = [a[k] - b[k] for k in keys]; n = len(d)
    if n < 2: return None
    mean = sum(d) / n; rnd = random.Random(SEED)
    boot = sorted(sum(rnd.choice(d) for _ in range(n)) / n for _ in range(B))
    ext = tot = 0
    for signs in itertools.product((1, -1), repeat=n):
        tot += 1; ext += abs(sum(x * s for x, s in zip(d, signs)) / n) >= abs(mean) - 1e-12
    return {"n": n, "diff": round(mean, 3), "ci95": [round(boot[int(.025 * B)], 3), round(boot[int(.975 * B) - 1], 3)], "p": ext / tot}

def holm(tests):
    order = sorted(range(len(tests)), key=lambda i: tests[i]["p"]); run = 0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(tests) - rank) * tests[i]["p"])); tests[i]["p_holm"] = round(run, 4)

ONE = ["qwenA", "qwenB", "spark", "e4b", "e2b"]
TWO = ["qwenA-r2", "lfm3", "lfm3-think", "lfm25", "granite", "spark17", "neohorse", "qwen2b", "s5", "tucano"]
cfg = {}
for k in ONE + TWO:
    c = config(k[:-6], "-think") if k.endswith("-think") else config(k)
    if c: cfg[k] = c
conf = [("spark", "qwenA"), ("e4b", "qwenA"), ("e4b", "e2b")] + [(k, "qwenA") for k in TWO if k not in ("qwenA-r2", "lfm3-think")]
expl = [("e2b", "qwenA"), ("qwenB", "qwenA"), ("qwenA-r2", "qwenA"), ("lfm3-think", "lfm3")]
def compare(pairs):
    out = []
    for a, b in pairs:
        if a in cfg and b in cfg:
            for end, key in (("unit", "cases"), ("patrol_recall", "seeds")):
                r = paired(cfg[a][key], cfg[b][key])
                if r: out.append({"a": a, "b": b, "endpoint": end, **r})
    return out
C, E = compare(conf), compare(expl)
holm(C)
for k, c in cfg.items():
    a = cfg["qwenA"]
    c["criteria"] = None if c["recall_pooled"] is None else {
        "recall": c["recall_pooled"] >= a["recall_pooled"] + 0.15 - 1e-9, "unit": c["unit_pooled"] >= 0.93, "invalid": c["invalid"] == 0,
        "false_positives": c["fp"] <= 1, "vram": c["vram_mib"] is not None and c["vram_mib"] <= 3700, "p50": c["p50_s"] is not None and c["p50_s"] <= a["p50_s"]}
res = {"configs": cfg, "confirmatory": C, "exploratory": E}
(R / "summary.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
for k, c in cfg.items():
    print(k, "unit", c["unit"], "recall", c["recall"], "runs", c["patrol_runs"], "fp", c["fp"], "inv", c["invalid"], "failreq", c["failed_requests"], "p50", c["p50_s"], "tps", c["unit_tok_s"], "vram", c["vram_mib"], "faults", c["major_faults"], "load", c.get("load_s"), c["criteria"])
for t in C: print("CONF", t)
for t in E: print("EXPL", t)
