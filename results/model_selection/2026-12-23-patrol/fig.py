"""python fig.py RAW_DIR OUT.png : recorded patrol recall per configuration and the upper bound if cut runs had succeeded."""
import json, sys, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
S = json.loads((pathlib.Path(sys.argv[1]) / "rescore-v2.json").read_text(encoding="utf-8"))["summary"]
keys = [k for k in S]
fig, ax = plt.subplots(figsize=(7, 0.24 * len(keys) + 1.3), layout="constrained")
for y, k in enumerate(keys):
    v = S[k]; lo, hi = v["recall_recorded"], v["recall_upper"]
    ax.plot([lo, hi], [y, y], color="#999999", lw=1.2, ls=":")
    ax.plot(hi, y, marker="o", mfc="white", mec="#0072B2", ls="none")
    ax.plot(lo, y, marker="o", color="#0072B2", ls="none")
    if v["runs_with_false_positive"]:
        ax.plot(1.08, y, marker="x", color="#D55E00"); ax.text(1.11, y, f"{v['runs_with_false_positive']}/5", va="center", fontsize=7)
ax.set_yticks(range(len(keys)), [f"{k}  (cut {S[k]['cut_runs']}/5)" for k in keys], fontsize=7)
ax.invert_yaxis(); ax.set_xlim(-0.03, 1.2); ax.set_xticks([0, .2, .4, .6, .8, 1])
ax.set_xlabel("Patrol recall, 5 seeds (filled: recorded; open: upper bound if cut runs had succeeded)\nx: runs with a false-positive finding", fontsize=8)
ax.grid(axis="x", alpha=.3); fig.savefig(sys.argv[2], dpi=200)
