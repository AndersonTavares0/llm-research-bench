#!/usr/bin/env python3
"""Stage 1 (Qwen only). Resumable: one JSON per arm/seed. No preset or service changes."""
import importlib.util, json, os, random, sys, threading, time
spec = importlib.util.spec_from_file_location("b", "bench_20261222.py"); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
OUT = "stage1-20261223"; os.makedirs(OUT, exist_ok=True)
STATE = "state.json"
MODEL = "qwen3.5:4b"
SAMP = dict(temperature=0.7, top_p=0.8, top_k=20, kwargs={"enable_thinking": False})
b.in_patrol_window = lambda: 27 <= time.localtime().tm_min <= 45
ACT = ("\n- A finding exists ONLY if you call create_finding. Writing it in a report records nothing. Never say a finding was created or resolved unless a tool call did it."
       "\n- Work one flagged resource at a time: read its current state, read its history or alert, then immediately call create_finding, call resolve_finding, or decide that no action is needed."
       "\n- Never repeat a tool call with the same arguments.")
VERIFY = ("Verification step before the final report: for every flagged resource, check whether you actually called create_finding or resolve_finding. "
          "If a real and persistent problem has no finding yet, call create_finding now. Do not add findings for conditions that have cleared.")
FINAL = "Stop investigating now. Write the final report in plain text (max 8 lines). Do not call any tools."
JSONQ = "Now return your conclusion for every flagged resource as JSON. Use action 'create' only for a real, persistent problem, 'resolve' for a stale active finding, otherwise 'none'."
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["resources"], "properties": {"resources": {"type": "array", "maxItems": 8, "items": {
    "type": "object", "additionalProperties": False, "required": ["resource_id", "action", "severity", "evidence"], "properties": {
        "resource_id": {"type": "string", "maxLength": 40}, "action": {"type": "string", "enum": ["create", "resolve", "none"]},
        "severity": {"type": "string", "enum": ["info", "watch", "warning", "critical"]}, "evidence": {"type": "string", "maxLength": 160}}}}}}
ARMS = ["en", "pt", "en-pt", "en-act", "en-verify", "en-compact"]
EXP = ["local-lvm", "vm-b", "vm-c"]

def state():
    d = json.load(open(STATE)); return d.get("state"), d.get("session"), d.get("active_requests", 0)

def wait_idle():
    while True:
        s = state()
        if s == ("production", None, 0) and not b.in_patrol_window(): return
        time.sleep(15)

def call(messages, tools, max_tokens, seed, extra=None):
    peak = [0]; stop = threading.Event()
    def mon():
        while not stop.wait(1):
            try: peak[0] = max(peak[0], state()[2])
            except Exception: pass
    th = threading.Thread(target=mon); th.start()
    r = b.chat(MODEL, messages, tools=tools, max_tokens=max_tokens, extra={"seed": seed, **(extra or {})}, **SAMP)
    stop.set(); th.join()
    r["overlap"] = peak[0] > 1
    return r

def compact(o):
    if isinstance(o, dict):
        return {k: ({"first": v[0]["v"], "last": v[-1]["v"], "min": round(min(p["v"] for p in v), 1), "max": round(max(p["v"] for p in v), 1), "hours": len(v)}
                    if k in ("last_24h", "points") and v else v) for k, v in o.items()}
    return o

def meta(r):
    return {"secs": round(r["secs"], 2), "finish": r.get("finish"), "usage": r.get("usage"), "timings": b.tinfo(r), "overlap": r.get("overlap"), "ok": r["ok"], "err": r.get("err")}

def run(arm, seed):
    random.seed(seed)
    lang = "pt" if arm == "pt" else "en"
    system = b.patrol_system(8000, 3.6, lang)
    if arm == "en-pt": system = system.replace("\n\nOperator notes:\n", "\n- Write the final report in Brazilian Portuguese. Tool names and enum values stay exactly as defined.\n\nOperator notes:\n")
    if arm == "en-act": system = system.replace("\n\nOperator notes:\n", ACT + "\n\nOperator notes:\n")
    user = b.SEED_PT if lang == "pt" else ("Triage flagged 5 resources:\n- local-lvm: used 91.2% (warning threshold 85%)\n- vm-b: memory 96% (alert A-231 firing)\n"
        "- vm-c: backup job failing\n- ct-a: cpu spike 71% at 02:05 (alert A-228 cleared)\n- backup-nfs: active finding F-12 'backup-nfs unreachable'\nInvestigate and report.")
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    created, resolved, reqs = [], [], []
    st = {"calls": 0, "invalid": 0, "repeated": 0, "failed_requests": 0, "turns": 0}
    seen = set(); verified = False; hit_limit = True
    for turn in range(12):
        r = call(msgs, b.TOOLS, 2048, seed * 100 + turn); reqs.append(meta(r))
        if not r["ok"]: st["failed_requests"] += 1; hit_limit = False; break
        st["turns"] += 1
        calls = b.parse_calls(r["msg"])
        if not calls:
            msgs.append({"role": "assistant", "content": r["msg"].get("content") or ""})
            if arm == "en-verify" and not verified:
                verified = True; msgs.append({"role": "user", "content": VERIFY}); continue
            hit_limit = False; break
        raws = json.loads(json.dumps(r["msg"]["tool_calls"]))
        for raw, (nm, args, ok, why) in zip(raws, calls):
            if why == "bad_json": raw["function"]["arguments"] = "{}"
        msgs.append({"role": "assistant", "content": r["msg"].get("content") or "", "tool_calls": raws})
        for raw, (nm, args, ok, why) in zip(r["msg"]["tool_calls"], calls):
            st["calls"] += 1
            key = (nm, json.dumps(args, sort_keys=True)); st["repeated"] += key in seen; seen.add(key)
            if not ok: st["invalid"] += 1
            o = b.mock_tool(nm, args) if ok else {"error": "invalid call: " + why}
            if arm == "en-compact": o = compact(o)
            if ok and nm == "create_finding": created.append(str(args.get("resource_id", "")).lower())
            if ok and nm == "resolve_finding" and args.get("finding_id") == "F-12": resolved.append("F-12")
            msgs.append({"role": "tool", "tool_call_id": raw.get("id") or f"call_{turn}", "content": json.dumps(o, separators=(",", ":")) if arm == "en-compact" else json.dumps(o)})
    msgs.append({"role": "user", "content": b.FINAL_PT if lang == "pt" else FINAL})
    r = call(msgs, None, 1024, seed * 100 + 99); reqs.append(meta(r))
    final = (r["msg"].get("content") or "") if r["ok"] else ""
    msgs.append({"role": "assistant", "content": final})
    jr = call(msgs + [{"role": "user", "content": JSONQ}], None, 1024, seed * 100 + 98,
              extra={"response_format": {"type": "json_schema", "json_schema": {"name": "findings", "schema": SCHEMA}}})
    try: js = json.loads(jr["msg"]["content"])["resources"]
    except Exception: js = None
    def score(ids):
        hit = [e for e in EXP if any(e in c for c in ids)]
        return {"recall": round(len(hit) / 3, 3), "fp": [c for c in ids if not any(e in c for e in EXP)], "duplicates": len(ids) - len(set(ids))}
    return {"arm": arm, "seed": seed, "finished": time.strftime("%F %T"), "created": created, "resolved_stale": bool(resolved), "tool": score(created),
            "json": None if js is None else score([x["resource_id"].lower() for x in js if x["action"] == "create"]), "json_raw": js, "json_request": meta(jr),
            "hit_turn_limit": hit_limit, "stats": st, "requests": reqs, "wall": round(sum(q["secs"] for q in reqs), 1), "messages": msgs}

errors = 0
for seed in range(1000, 1016):
    for arm in ARMS:
        p = f"{OUT}/{arm}.s{seed}.json"
        if os.path.exists(p): continue
        wait_idle()
        res = run(arm, seed)
        if res["stats"]["failed_requests"]:
            errors += 1
            print("FAILED", arm, seed, [q["err"] for q in res["requests"] if not q["ok"]][:1], flush=True)
        else: errors = 0
        json.dump(res, open(p + ".tmp", "w"), indent=1, ensure_ascii=False); os.replace(p + ".tmp", p)
        print(time.strftime("%T"), arm, seed, "tool", res["tool"], "json", res["json"] and res["json"]["recall"], "turns", res["stats"]["turns"], "wall", res["wall"], flush=True)
        if errors >= 4: sys.exit("4 consecutive failed runs: stopping")
print("STAGE1DONE")
