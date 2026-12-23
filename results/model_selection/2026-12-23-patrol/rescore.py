#!/usr/bin/env python3
"""Scorer v2: python rescore.py RAW_DIR  -> rescore-v2.json.

v1 (summary.json) is kept unchanged. v2 does not alter any recall value; it marks patrol runs that the harness cut
(a response reached the turn token cap (700, x4 in thinking runs), or the run aborted after a cut tool call) and gives bounds:
lower = recall as recorded, upper = cut runs counted as 1.0.
"""
import collections, json, pathlib, sys
R = pathlib.Path(sys.argv[1])
rows = []
for f in sorted(R.glob("*.20261222.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    if not isinstance(d, dict) or "patrol" not in d:
        continue
    requests = d["requests"]
    n = sum(r["stats"]["turns"] + bool(r["final_ok"]) for r in d["patrol"])
    tail, i = requests[len(requests) - n:], 0
    cap = 700 * d["args"].get("gen_mult", 1)  # thinking runs had a 4x cap
    for r in d["patrol"]:
        capped = []
        for _ in r["per_turn"]:
            capped.append(tail[i]["usage"]["completion_tokens"] >= cap)
            i += 1
        i += bool(r["final_ok"])
        aborted = bool(r["stats"]["failed_requests"])
        if aborted:
            kind = "aborted_after_cut_tool_call"
        elif r["recall"] == 1:
            kind = "complete"
        elif r["stats"]["turns"] == 12 and r["per_turn"][-1]["calls"]:
            kind = "loop_to_turn_limit"
        elif capped and capped[-1] and not r["per_turn"][-1]["calls"]:
            kind = "text_report_cut_at_cap"
        elif r["stats"]["turns"] == 1 and not r["tools_used"]:
            kind = "no_tool_use"
        elif not r["created"]:
            kind = "reports_in_text_never_creates"
        else:
            kind = "creates_only_some"
        rows.append({"file": f.name[:-len(".20261222.json")], "seed": r["seed"], "recall": r["recall"], "cut": aborted or any(capped),
                     "kind": kind, "false_positives": r["false_positive_findings"], "duplicates": len(r["created"]) - len(set(r["created"]))})
summary = {}
for name in sorted({x["file"] for x in rows}):
    g = [x for x in rows if x["file"] == name]
    summary[name] = {"runs": len(g), "cut_runs": sum(x["cut"] for x in g),
                     "recall_recorded": round(sum(x["recall"] for x in g) / len(g), 3),
                     "recall_upper": round(sum(1 if x["cut"] else x["recall"] for x in g) / len(g), 3),
                     "kinds": dict(collections.Counter(x["kind"] for x in g)),
                     "false_positive_findings": sum(len(x["false_positives"]) for x in g),
                     "runs_with_false_positive": sum(bool(x["false_positives"]) for x in g),
                     "duplicate_findings": sum(x["duplicates"] for x in g)}
(R / "rescore-v2.json").write_text(json.dumps({"scorer": "v2", "summary": summary, "runs": rows}, indent=1) + "\n", encoding="utf-8", newline="\n")
for k, v in summary.items():
    print(k.ljust(22), v["runs"], v["cut_runs"], v["recall_recorded"], v["recall_upper"], v["runs_with_false_positive"], v["duplicate_findings"])
