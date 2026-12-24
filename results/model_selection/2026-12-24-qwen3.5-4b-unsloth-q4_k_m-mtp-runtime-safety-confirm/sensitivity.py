#!/usr/bin/env python3
"""python sensitivity.py : results with every run and without the runs listed in contaminated-runs.json."""
import json, glob, random, itertools, statistics as st
from pathlib import Path
HERE = Path(__file__).parent
S1 = HERE.parent / "2026-12-23-qwen3.5-4b-unsloth-q4_k_m-mtp-agent-loop" / "raw"
S2 = HERE / "raw"
BAD = {r["run"]: r for r in json.loads((HERE / "contaminated-runs.json").read_text(encoding="utf-8"))["runs"]}
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))

def paired(d):
    n = len(d); rnd = random.Random(20261222)
    bo = sorted(sum(rnd.choice(d) for _ in range(n)) / n for _ in range(20000))
    nz = [x for x in d if abs(x) > 1e-9]; obs = abs(sum(nz))
    p = sum(abs(sum(x * s for x, s in zip(nz, g))) >= obs - 1e-9 for g in itertools.product((1, -1), repeat=len(nz))) / 2 ** len(nz)
    return {"n": n, "diff": round(sum(d) / n, 3), "ci": [round(bo[500], 3), round(bo[19499], 3)], "p": round(p, 4)}

def holm(rows):
    order = sorted(range(len(rows)), key=lambda i: rows[i]["p"]); run = 0
    for rank, i in enumerate(order):
        run = max(run, min(1, (len(rows) - rank) * rows[i]["p"])); rows[i]["p_holm"] = round(run, 4)

METRICS = {"tool recall": lambda d: d["tool"]["recall"], "tool fp": lambda d: len(d["tool"]["fp"]),
           "json recall": lambda d: d["json"]["recall"], "json fp": lambda d: len(d["json"]["fp"]), "wall s": lambda d: d["wall"]}

def block(title, runs, bad, base):
    arms = sorted({a for a, _ in runs}, key=lambda a: (a != base, a))
    for label, excl in (("all runs", set()), ("without contaminated", bad)):
        print(f"\n## {title}, {label}")
        for a in arms:
            g = [d for k, d in runs.items() if k[0] == a and k not in excl]
            print(f"{a:11} n={len(g):2} tool {st.mean(d['tool']['recall'] for d in g):.3f} fp {sum(len(d['tool']['fp']) for d in g):2}"
                  f"  json {st.mean(d['json']['recall'] for d in g):.3f} fp {sum(len(d['json']['fp']) for d in g):2}  wall med {st.median(d['wall'] for d in g):.0f}")
        others = [a for a in arms if a != base]
        for name, f in METRICS.items():
            rows = []
            for a in others:
                seeds = sorted(s for x, s in runs if x == a and (a, s) not in excl and (base, s) not in excl)
                rows.append(paired([f(runs[(a, s)]) - f(runs[(base, s)]) for s in seeds]))
            holm(rows)
            for a, r in zip(others, rows):
                print(f"  {a} - {base} {name}: {r['diff']:+.3f} {r['ci']} n={r['n']} p={r['p']} holm={r['p_holm']}")
        g = [d for k, d in runs.items() if k not in excl]
        print(f"  pooled: n={len(g)} json recall {st.mean(d['json']['recall'] for d in g):.3f} tool recall {st.mean(d['tool']['recall'] for d in g):.3f}"
              f" json-tool {st.mean(d['json']['recall'] - d['tool']['recall'] for d in g):+.3f}")

def read(folder, stage, sub=""):
    runs, bad = {}, set()
    for p in sorted(glob.glob(str(folder / sub / "*.s*.json"))):
        d = load(p); k = (d["arm"], d["seed"]); runs[k] = d
        if "/".join(x for x in (stage, sub, Path(p).name) if x) in BAD:
            bad.add(k)
    return runs, bad

r, b = read(S1, "stage1"); block("Stage 1 (seeds 1000-1015)", r, b, "en")
q, _ = read(S2, "stage2", "Q")
c, b = read(S2, "stage2", "C"); block("Stage 2 block C (seeds 3000-3015)", c, b, "base")
k, _ = read(S2, "stage2", "K")
every = list(q.values()) + list(k.values()) + list(c.values())
clean = list(q.values()) + list(k.values()) + [d for key, d in c.items() if key not in b]
for label, g in (("all runs", every), ("without contaminated", clean)):
    print(f"\n## Stage 2 patrol pooled, {label}: n={len(g)} json recall {st.mean(d['json']['recall'] for d in g):.3f}"
          f" tool recall {st.mean(d['tool']['recall'] for d in g):.3f} runs with json fp {sum(bool(d['json']['fp']) for d in g)}")
    t = [x["timings"] for p in sorted(g, key=id) for x in p["requests"] + [p["json_request"]]]
    secs = sum(x["secs"] for p in g for x in p["requests"] + [p["json_request"]])
    print(f"   prompt-processing share {sum(x['prompt_ms'] for x in t) / 1000 / secs:.3f}")

# Runtime replay: the same request indices are dropped from every configuration.
drop = {i for n, v in BAD.items() if "/R/" in n for i in v["own_requests_that_followed_a_foreign_one"]}
for label, excl in (("all 33 requests", set()), (f"without requests {sorted(drop)}", drop)):
    print(f"\n## Stage 2 block R, {label}")
    for name in ("mtp0", "mtp1", "mtp2", "mtp3", "mtp4", "mtp2-postreboot", "mtp2-ub512"):
        rows = [x for i, x in enumerate(load(S2 / "R" / f"{name}.json")["rows"]) if i not in excl]
        t = [x["timings"] for x in rows]
        print(f"{name:16} wall {sum(x['secs'] for x in rows):7.1f}  generation {sum(x['predicted_n'] for x in t) / sum(x['predicted_ms'] for x in t) * 1000:.1f} tok/s"
              f"  prompt share {sum(x['prompt_ms'] for x in t) / 1000 / sum(x['secs'] for x in rows):.2f}")
