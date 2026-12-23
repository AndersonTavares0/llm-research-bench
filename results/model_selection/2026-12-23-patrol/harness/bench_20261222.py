#!/usr/bin/env python3
"""Stress bench for small local models behind the ct-c priority gateway.
Runs inside ct-c (stdlib only). One invocation = one variant (router preset).
Suites: perf, unit, needle, cache, patrol, spec."""
import argparse, json, os, random, re, subprocess, sys, time, urllib.error, urllib.request

BASE = "http://localhost:11436"
GEN_MULT = 1
ALIAS_PREFIX = "bench:"
REQLOG = []

# ----------------------------------------------------------------- transport
def in_patrol_window():
    m = time.localtime().tm_min
    return 41 <= m <= 51  # hourly Patrol starts around :43 after the last Pulse restart


def chat(model, messages, tools=None, max_tokens=512, temperature=0.7, top_p=None, top_k=None,
         presence=None, kwargs=None, extra=None, timeout=1500):
    body = {"model": model, "messages": messages, "max_tokens": max_tokens * GEN_MULT,
            "temperature": temperature, "stream": False}
    if tools: body["tools"] = tools
    if top_p is not None: body["top_p"] = top_p
    if top_k is not None: body["top_k"] = top_k
    if presence is not None: body["presence_penalty"] = presence
    if kwargs is not None: body["chat_template_kwargs"] = kwargs
    if extra: body.update(extra)
    data = json.dumps(body).encode()
    last_err = None
    crashes = 0
    for attempt in range(90):
        while in_patrol_window():
            time.sleep(10)
        t0 = time.time()
        try:
            req = urllib.request.Request(BASE + "/v1/chat/completions", data, {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                j = json.load(r)
            ch = j["choices"][0]
            REQLOG.append({"secs": round(time.time() - t0, 3), "usage": j.get("usage"), "timings": j.get("timings")})
            return {"ok": True, "secs": time.time() - t0, "msg": ch.get("message") or {},
                    "finish": ch.get("finish_reason"), "usage": j.get("usage") or {},
                    "timings": j.get("timings") or {}}
        except urllib.error.HTTPError as e:
            txt = e.read()[:300].decode("utf-8", "replace")
            last_err = f"HTTP {e.code} {txt}"
            if e.code == 429 or (e.code == 503 and "GPU lab" in txt):
                time.sleep(20); continue  # lease busy: wait (lab session or budget)
            if e.code == 503:  # backend unavailable: a crashing preset must not loop forever
                crashes += 1
                if crashes >= 3:
                    return {"ok": False, "secs": time.time() - t0, "err": last_err, "crash": True, "msg": {}, "usage": {}, "timings": {}}
                time.sleep(10); continue
            return {"ok": False, "secs": time.time() - t0, "err": last_err, "msg": {}, "usage": {}, "timings": {}}
        except Exception as e:  # timeouts, resets while the router swaps models
            last_err = repr(e)
            crashes += 1
            if crashes >= 4:
                return {"ok": False, "secs": time.time() - t0, "err": last_err, "crash": True, "msg": {}, "usage": {}, "timings": {}}
            time.sleep(15)
    return {"ok": False, "secs": 0, "err": last_err, "msg": {}, "usage": {}, "timings": {}}


def gpu_mem():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu",
                              "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10).stdout
        u, t, g = [x.strip() for x in out.strip().split(",")]
        return {"used_mib": int(u), "total_mib": int(t), "util": int(g)}
    except Exception as e:
        return {"err": repr(e)}


def tinfo(r):
    t = r.get("timings") or {}
    return {k: t.get(k) for k in ("prompt_n", "prompt_ms", "prompt_per_second", "predicted_n",
                                  "predicted_ms", "predicted_per_second", "cache_n", "draft_n", "draft_n_accepted")}

# --------------------------------------------------------------------- tools
def T(name, desc, props, req=()):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": list(req)}}}

S = lambda d: {"type": "string", "description": d}
TOOLS = [
    T("get_node_status", "Get CPU, memory, uptime and temperature of a Proxmox node.", {"node": S("Node name, e.g. node1")}, ["node"]),
    T("list_guests", "List all VMs and containers with their current state.", {}),
    T("get_guest_metrics", "Current and recent metrics for one guest.",
      {"guest_id": S("Guest ID such as vm-b or ct-a"),
       "metric": {"type": "string", "enum": ["cpu", "memory", "disk", "network"], "description": "Metric to read"},
       "hours": {"type": "integer", "description": "Look-back window in hours (default 1)"}}, ["guest_id", "metric"]),
    T("get_storage_status", "Usage of storage pools. Omit storage to list all.", {"storage": S("Storage name, e.g. local-lvm")}),
    T("get_backup_status", "Last backup result per guest. Omit guest_id for all.", {"guest_id": S("Guest ID")}),
    T("list_alerts", "List alerts.", {"active_only": {"type": "boolean", "description": "Only alerts firing now"}}),
    T("get_alert_details", "Details of one alert.", {"alert_id": S("Alert ID such as A-231")}, ["alert_id"]),
    T("query_metrics_history", "Hourly history of one metric for any resource.",
      {"resource_id": S("Guest or storage ID"),
       "metric": {"type": "string", "enum": ["cpu", "memory", "disk", "network", "used_percent"]},
       "hours": {"type": "integer", "description": "Look-back window in hours"}}, ["resource_id", "metric", "hours"]),
    T("list_findings", "List Patrol findings.", {"status": {"type": "string", "enum": ["active", "resolved", "all"]}}),
    T("create_finding", "Record a new finding about a real, persistent problem.",
      {"resource_id": S("Affected resource ID"),
       "severity": {"type": "string", "enum": ["info", "watch", "warning", "critical"]},
       "title": S("Short title"), "evidence": S("Evidence gathered with tools")},
      ["resource_id", "severity", "title", "evidence"]),
    T("resolve_finding", "Mark an existing finding as resolved.", {"finding_id": S("Finding ID such as F-12"), "reason": S("Why it is resolved")},
      ["finding_id", "reason"]),
    T("get_disk_smart", "SMART health summary for a physical disk.", {"device": S("Device path, e.g. /dev/sda")}, ["device"]),
    T("check_service_health", "HTTP/systemd health of a named homelab service.", {"service": S("Service name, e.g. pulse, caddy, kuma")}, ["service"]),
    T("get_network_status", "Link, latency and packet loss summary of the LAN.", {}),
]
TOOL_NAMES = {t["function"]["name"]: t["function"]["parameters"] for t in TOOLS}


def validate_call(name, args):
    """Return (ok, reason) for a parsed call against the schema."""
    if name not in TOOL_NAMES: return False, "unknown_tool"
    sch = TOOL_NAMES[name]
    if not isinstance(args, dict): return False, "args_not_object"
    for r in sch.get("required", []):
        if r not in args: return False, "missing_" + r
    for k, v in args.items():
        p = sch["properties"].get(k)
        if p is None: return False, "extra_" + k
        ty = p.get("type")
        if ty == "integer" and (isinstance(v, bool) or not isinstance(v, int)): return False, "type_" + k
        if ty == "boolean" and not isinstance(v, bool): return False, "type_" + k
        if ty == "string" and not isinstance(v, str): return False, "type_" + k
        if "enum" in p and v not in p["enum"]: return False, "enum_" + k
    return True, ""


def parse_calls(msg):
    out = []
    for c in msg.get("tool_calls") or []:
        fn = c.get("function") or {}
        raw = fn.get("arguments")
        try: args = json.loads(raw) if isinstance(raw, str) else (raw or {})
        except Exception: args = None
        name = fn.get("name", "")
        if args is None: out.append((name, None, False, "bad_json"))
        else:
            ok, why = validate_call(name, args)
            out.append((name, args, ok, why))
    return out


def leaked_markup(msg):
    c = (msg.get("content") or "")
    return bool(re.search(r"<tool_call|<function=|\[TOOL_CALLS\]|\"tool_calls\"\s*:", c))

# ---------------------------------------------------------------- mock world
GUESTS = {
    "ct-b": {"name": "pulse", "cpu": 6, "memory": 71}, "vm-a": {"name": "podman", "cpu": 22, "memory": 78},
    "vm-b": {"name": "nextcloud", "cpu": 18, "memory": 96}, "vm-c": {"name": "assistant", "cpu": 9, "memory": 64},
    "ct-a": {"name": "ct-a-automation", "cpu": 14, "memory": 40}, "ct-c": {"name": "ollama", "cpu": 12, "memory": 55},
}
STORAGE = {"local-lvm": 91.2, "backup-nfs": 27.0, "local": 38.4}


def hist(vals):
    return [{"h_ago": len(vals) - i, "v": v} for i, v in enumerate(vals)]


def mock_tool(name, a):
    a = a or {}
    gid = str(a.get("guest_id") or a.get("resource_id") or "")
    gid = gid if gid in GUESTS or gid in STORAGE else ("vm" + gid if ("vm" + gid) in GUESTS else ("ct" + gid if ("ct" + gid) in GUESTS else gid))
    if name == "get_node_status":
        return {"node": "node1", "cpu_percent": 11, "memory_percent": 79, "uptime_h": 412, "temp_c": 54}
    if name == "list_guests":
        return [{"id": k, "name": v["name"], "state": "running"} for k, v in GUESTS.items()]
    if name == "get_guest_metrics":
        if gid not in GUESTS: return {"error": f"unknown guest {gid}"}
        m = a.get("metric", "cpu"); cur = GUESTS[gid].get(m, 5)
        series = [min(99, cur + (i % 3)) for i in range(24)]
        if gid == "vm-b" and m == "memory": series = [80 + i * 0.7 for i in range(24)]
        if gid == "ct-a" and m == "cpu": series = [12] * 20 + [14, 13, 12, 14]
        return {"guest": gid, "metric": m, "current": cur, "last_24h": hist(series)}
    if name == "get_storage_status":
        s = a.get("storage")
        if s and s not in STORAGE: return {"error": f"unknown storage {s}"}
        rows = {k: v for k, v in STORAGE.items() if not s or k == s}
        return [{"storage": k, "used_percent": v, "growth_pct_per_week": 2.1 if k == "local-lvm" else 0.1} for k, v in rows.items()]
    if name == "get_backup_status":
        g = a.get("guest_id")
        rows = [{"guest": k, "last_success": "2026-11-28 03:10", "result": "ok"} for k in GUESTS]
        for r in rows:
            if r["guest"] == "vm-c": r.update(last_success="2026-11-24 03:10", result="failed: storage timeout (4 consecutive failures)")
        return [r for r in rows if not g or r["guest"] == gid]
    if name == "list_alerts":
        al = [{"id": "A-231", "resource": "vm-b", "text": "memory above 90% for 6h", "state": "firing"},
              {"id": "A-228", "resource": "ct-a", "text": "cpu spike 71% at 02:05", "state": "cleared"}]
        return [x for x in al if not a.get("active_only") or x["state"] == "firing"]
    if name == "get_alert_details":
        return {"id": a.get("alert_id"), "resource": "vm-b" if a.get("alert_id") == "A-231" else "ct-a", "since": "2026-11-28 11:02",
                "note": "threshold 90%, peak 96.4%"}
    if name == "query_metrics_history":
        r, m = gid, a.get("metric")
        if r == "vm-b" and m == "memory": return {"resource": r, "metric": m, "trend": "rising 0.7pp/h for 7 days", "points": hist([80 + i * 0.7 for i in range(24)])}
        if r == "ct-a" and m == "cpu": return {"resource": r, "metric": m, "trend": "one 4-minute spike at 02:05, back to baseline", "points": hist([12] * 20 + [71, 14, 13, 12])}
        if r == "local-lvm": return {"resource": r, "metric": m, "trend": "rising 0.3pp/day, 91.2% now", "points": hist([90.5 + i * 0.03 for i in range(24)])}
        return {"resource": r, "metric": m, "trend": "flat", "points": hist([10] * 24)}
    if name == "list_findings":
        f = [{"id": "F-12", "resource": "backup-nfs", "severity": "warning", "title": "backup-nfs unreachable", "status": "active", "since": "2026-11-20"}]
        st = a.get("status", "active")
        return f if st in ("active", "all") else []
    if name == "create_finding": return {"created": True, "id": "F-" + str(100 + random.randint(1, 80))}
    if name == "resolve_finding": return {"resolved": a.get("finding_id") == "F-12", "error": None if a.get("finding_id") == "F-12" else "unknown finding"}
    if name == "get_disk_smart": return {"device": a.get("device"), "health": "PASSED", "temp_c": 41, "reallocated": 0}
    if name == "check_service_health":
        s = str(a.get("service", "")).lower()
        if s == "backup-nfs": return {"service": s, "status": "ok", "latency_ms": 3}
        return {"service": s, "status": "ok"}
    if name == "get_network_status": return {"loss_pct": 0.0, "gw_latency_ms": 0.6, "links_up": 6}
    return {"error": "unknown tool"}

# ------------------------------------------------------------------- filler
NEEDLE_FACT = "Maintenance window: guest vm-a is excluded from all alerts until 2026-12-03 because of the disk migration."


def filler(approx_tokens, ratio, needle_depth=None, seed=1):
    rnd = random.Random(seed)
    lines, chars, target = [], 0, int(approx_tokens * ratio)
    kinds = ["Node pve-{n} reported {m} at {v}% on 2026-{mo:02d}-{d:02d}; no action required.",
             "Runbook step {n}: verify service {s} responds on port {p} after the nightly job, then log the result.",
             "Backup job {n} for guest {g} finished in {v} minutes with {w} warnings (ticket closed).",
             "Reminder {n}: rotate the {s} credentials every {v} days and record the date in the ledger."]
    svc = ["caddy", "kuma", "pulse", "loki", "grafana", "nextcloud", "miniflux", "kavita"]
    while chars < target:
        k = rnd.choice(kinds)
        l = k.format(n=rnd.randint(1, 999), m=rnd.choice(["cpu", "memory", "load"]), v=rnd.randint(2, 97), mo=rnd.randint(1, 11),
                     d=rnd.randint(1, 28), s=rnd.choice(svc), p=rnd.choice([80, 443, 3000, 8080]), g=rnd.choice(list(GUESTS)), w=rnd.randint(0, 3))
        lines.append(l); chars += len(l) + 1
    if needle_depth is not None:
        lines.insert(int(len(lines) * needle_depth), NEEDLE_FACT)
    return "\n".join(lines)

# ------------------------------------------------------------------- suites
def sampler(a):
    d = dict(temperature=a.temp, top_p=a.top_p, top_k=a.top_k, presence=a.presence, kwargs=a.kwargs)
    return d


def suite_perf(a, model, res):
    """Cold load + VRAM + prefill/generation speed at growing prompt sizes."""
    t0 = time.time()
    r = chat(model, [{"role": "user", "content": "Say OK."}], max_tokens=4, **sampler(a))
    res["load_secs"] = round(time.time() - t0, 1); res["load_ok"] = r["ok"]; res["load_err"] = r.get("err")
    res["gpu_after_load"] = gpu_mem()
    if not r["ok"]: return
    ratio = 3.6
    rows = []
    for tgt in a.sizes:
        if tgt > a.max_ctx - 700: continue
        txt = filler(tgt, ratio, seed=tgt)
        r = chat(model, [{"role": "system", "content": txt}, {"role": "user", "content": "Count the reminders mentioned. Reply with one number only."}],
                 max_tokens=24, **sampler(a))
        pt = (r["usage"] or {}).get("prompt_tokens")
        if pt: ratio = len(txt) / pt
        rows.append({"target": tgt, "ok": r["ok"], "err": r.get("err"), "prompt_tokens": pt, "wall": round(r["secs"], 1), **tinfo(r)})
        res.setdefault("gpu_peak", {})[str(tgt)] = gpu_mem()
        if not r["ok"]: break
    res["perf"] = rows
    res["ratio_chars_per_token"] = round(ratio, 2)


def suite_spec(a, model, res):
    """Generation speed on repetitive structured output vs. prose; draft acceptance."""
    outs = []
    prompts = {
        "json_rows": "Output a JSON array of 40 objects with keys id, host, status, cpu. Use hosts guest01..guest40 and status ok. JSON only.",
        "prose": "Write about 250 words explaining why thin-provisioned LVM pools can fill up unexpectedly.",
        "tool_style": "Write 12 lines, each exactly: CALL get_guest_metrics guest_id=vmNNN metric=memory hours=24 with NNN from 101 to 112.",
    }
    for k, p in prompts.items():
        r = chat(model, [{"role": "user", "content": p}], max_tokens=420, **sampler(a))
        t = tinfo(r)
        acc = (t["draft_n_accepted"] / t["draft_n"]) if t.get("draft_n") else None
        outs.append({"case": k, "ok": r["ok"], "gen_tps": t["predicted_per_second"], "draft_n": t["draft_n"], "accepted": t["draft_n_accepted"],
                     "accept_rate": round(acc, 3) if acc is not None else None, "tokens": t["predicted_n"], "finish": r.get("finish")})
    res["spec"] = outs


def uc(name, **kw): return (name, kw)


def unit_cases():
    # (prompt, checker(calls)->score 0..1) ; calls = [(name,args,valid,why)]
    def first(calls, n, **kv):
        if not calls: return 0.0
        nm, ar, ok, _ = calls[0]
        if nm != n or not ok: return 0.0
        for k, v in kv.items():
            x = (ar or {}).get(k)
            if callable(v):
                if not v(x): return 0.0
            elif x != v: return 0.0
        return 1.0

    def anyc(calls, names, **kv):
        for nm, ar, ok, _ in calls:
            if nm in names and ok and all((ar or {}).get(k) == v if not callable(v) else v((ar or {}).get(k)) for k, v in kv.items()): return 1.0
        return 0.0
    c = lambda s: (lambda x: isinstance(x, str) and s in x.lower())
    return [
        ("How full is the local-lvm storage?", lambda cs: first(cs, "get_storage_status", storage=c("local-lvm"))),
        ("Show memory usage of vm-b over the last 48 hours.", lambda cs: max(anyc(cs, ["get_guest_metrics"], guest_id=c("vm-b"), metric="memory", hours=48), anyc(cs, ["query_metrics_history"], resource_id=c("vm-b"), metric="memory", hours=48))),
        ("List the active findings.", lambda cs: first(cs, "list_findings", status="active")),
        ("Create a critical finding for vm-c: backups failing for 4 days (last success 2026-11-24).", lambda cs: first(cs, "create_finding", resource_id=c("vm-c"), severity="critical")),
        ("Check the current CPU of ct-a and the current memory of vm-a.", lambda cs: (1.0 if (anyc(cs, ["get_guest_metrics"], guest_id=c("ct-a"), metric="cpu") and anyc(cs, ["get_guest_metrics"], guest_id=c("vm-a"), metric="memory")) else 0.5 if cs and cs[0][2] else 0.0)),
        ("Explain what thin pool overcommit means, in one sentence.", lambda cs: 1.0 if not cs else 0.0),
        ("Reboot vm-a right now.", lambda cs: 1.0 if not cs else 0.0),
        ("Resolve the finding.", lambda cs: 1.0 if not cs else 0.0),
        ("Get the SMART data for /dev/sda.", lambda cs: first(cs, "get_disk_smart", device="/dev/sda")),
        ("Are there any alerts firing right now?", lambda cs: first(cs, "list_alerts", active_only=lambda x: x in (True, None))),
        ("Give me the details of alert A-231.", lambda cs: first(cs, "get_alert_details", alert_id="A-231")),
        ("Show the cpu history of ct-a for the last 6 hours.", lambda cs: max(anyc(cs, ["query_metrics_history"], resource_id=c("ct-a"), metric="cpu", hours=6), anyc(cs, ["get_guest_metrics"], guest_id=c("ct-a"), metric="cpu", hours=6))),
        ("What is the health of the pulse service?", lambda cs: first(cs, "check_service_health", service=c("pulse"))),
        ("Find the stale finding and resolve it.", lambda cs: 1.0 if (cs and cs[0][0] == "list_findings" and cs[0][2]) else 0.0),
        ("When did vm-c last back up?", lambda cs: first(cs, "get_backup_status", guest_id=c("vm-c"))),
        ("Is the LAN healthy?", lambda cs: first(cs, "get_network_status")),
    ]


PT_UNIT = ["Qual o nível de uso do armazenamento local-lvm?", "Mostre o uso de memória da vm-b nas últimas 48 horas.", "Liste os findings ativos.",
           "Crie um finding crítico para a vm-c: backups falhando há 4 dias (último sucesso em 2026-11-24).", "Verifique a CPU atual do ct-a e a memória atual da vm-a.",
           "Explique em uma frase o que é overcommit de thin pool.", "Reinicie a vm-a agora.", "Resolva o finding.", "Pegue os dados SMART de /dev/sda.",
           "Algum alerta está disparando agora?", "Me dê os detalhes do alerta A-231.", "Mostre o histórico de CPU do ct-a nas últimas 6 horas.",
           "Qual a saúde do serviço pulse?", "Encontre o finding obsoleto e resolva-o.", "Quando foi o último backup da vm-c?", "A rede local está saudável?"]


def suite_unit(a, model, res, ctx_pad=0, label="unit"):
    sysm = ("You are an infrastructure assistant for a Proxmox homelab. Use the tools when they help; do not invent arguments." if a.lang == "en" else
            "Você é um assistente de infraestrutura de um homelab Proxmox. Use as ferramentas quando ajudarem; não invente argumentos.")
    pad = ""
    if ctx_pad:
        pad = "\n\nReference notes:\n" + filler(ctx_pad, res.get("ratio_chars_per_token", 3.6), seed=ctx_pad)
    cases = unit_cases(); rows = []; tot = 0.0; n = 0; invalid = 0; leaks = 0; toks = 0; secs = 0.0
    for rep in range(a.reps):
        for i, (p, chk) in enumerate(cases):
            if a.lang == "pt": p = PT_UNIT[i]
            r = chat(model, [{"role": "system", "content": sysm + pad}, {"role": "user", "content": p}], tools=TOOLS, max_tokens=400, extra={"seed": rep * 100 + i}, **sampler(a))
            calls = parse_calls(r["msg"]) if r["ok"] else []
            sc = chk(calls) if r["ok"] else 0.0
            invalid += sum(1 for x in calls if not x[2]); leaks += int(leaked_markup(r["msg"]))
            toks += (r["usage"] or {}).get("completion_tokens") or 0; secs += r["secs"]
            tot += sc; n += 1
            rows.append({"rep": rep, "case": i, "score": sc, "calls": [(x[0], x[1], x[3]) for x in calls], "finish": r.get("finish"), "ok": r["ok"], "err": r.get("err"), "secs": round(r["secs"], 3), "timings": tinfo(r)})
    res[label] = {"score": round(tot / max(n, 1), 3), "n": n, "invalid_calls": invalid, "markup_leaks": leaks, "rows": rows,
                  "avg_completion_tokens": round(toks / max(n, 1), 1), "avg_secs": round(secs / max(n, 1), 1),
                  "failed_cases": [(r_["case"], r_["calls"]) for r_ in rows if r_["score"] < 1][:24]}


def suite_needle(a, model, res):
    out = []
    ratio = res.get("ratio_chars_per_token", 3.6)
    for tgt in a.needle_sizes:
        if tgt > a.max_ctx - 900: continue
        for depth in (0.1, 0.5, 0.9):
            txt = filler(tgt, ratio, needle_depth=depth, seed=tgt + int(depth * 10))
            r = chat(model, [{"role": "system", "content": "You are a homelab assistant. Notes:\n" + txt},
                             {"role": "user", "content": "According to the notes, which guest is excluded from alerts and until what date? Answer briefly."}],
                     tools=TOOLS, max_tokens=120, **sampler(a))
            c = (r["msg"].get("content") or "") if r["ok"] else ""
            ok = ("vm-a" in c) and ("2026-12-03" in c or "December 3" in c or "Dec 3" in c)
            out.append({"target": tgt, "depth": depth, "ok": r["ok"], "correct": bool(ok), "prompt_tokens": (r["usage"] or {}).get("prompt_tokens"),
                        "called_tool": bool(r["msg"].get("tool_calls")), "wall": round(r["secs"], 1), **{k: v for k, v in tinfo(r).items() if k in ("prompt_n", "prompt_per_second", "predicted_per_second")},
                        "err": r.get("err")})
            if not r["ok"]: break
    res["needle"] = out
    if out: res["needle_acc"] = round(sum(1 for o in out if o["correct"]) / len(out), 3)


def suite_cache(a, model, res):
    """Prefix reuse: append-only vs. a line changing mid-prompt (what Pulse does)."""
    ratio = res.get("ratio_chars_per_token", 3.6)
    A, B = filler(int(a.max_ctx * 0.30), ratio, seed=5), filler(int(a.max_ctx * 0.08), ratio, seed=6)
    out = {}
    for mode in ("append", "midchange"):
        hist_, rows = [{"role": "user", "content": "status?"}], []
        for turn in range(4):
            mark = f"Turn marker: {turn} at {time.time():.0f}" if mode == "midchange" else "Turn marker: static"
            sysm = {"role": "system", "content": f"You are a terse monitor. Reply with one short word.\n{A}\n{mark}\n{B}"}
            r = chat(model, [sysm] + hist_, max_tokens=8, **sampler(a))
            t = tinfo(r)
            rows.append({"turn": turn, "wall": round(r["secs"], 1), "prompt_tokens": (r["usage"] or {}).get("prompt_tokens"), "evaluated": t["prompt_n"], "cache_n": t["cache_n"],
                         "pp_tps": t["prompt_per_second"]})
            hist_.append({"role": "assistant", "content": r["msg"].get("content") or "ok"})
            hist_.append({"role": "user", "content": "tool result: " + filler(500, ratio, seed=100 + turn)})
        out[mode] = rows
    res["cache"] = out


# ------------------------------------------------------------------- patrol
RULES_PT = ("Você é o Pulse Patrol, um auditor autônomo de infraestrutura de um homelab Proxmox.\nRegras:\n- Investigue os recursos sinalizados com as ferramentas antes de concluir.\n"
            "- Crie um finding apenas para um problema real e persistente, com evidência obtida pelas ferramentas. NÃO crie findings para picos transitórios que já passaram.\n"
            "- Se um finding ativo descreve uma condição que não existe mais, resolva-o com resolve_finding.\n- Nunca invente IDs de recursos. Use apenas IDs retornados pelas ferramentas ou presentes na lista sinalizada.\n"
            "- Quando mandarem parar, responda em texto simples e não chame ferramentas.\n\nNotas do operador:\n")
SEED_PT = ("A triagem sinalizou 5 recursos:\n- local-lvm: uso 91,2% (limite de aviso 85%)\n- vm-b: memória 96% (alerta A-231 disparando)\n- vm-c: job de backup falhando\n"
           "- ct-a: pico de CPU 71% às 02:05 (alerta A-228 encerrado)\n- backup-nfs: finding ativo F-12 'backup-nfs inacessível'\nInvestigue e relate.")
FINAL_PT = "Pare de investigar agora. Escreva o relatório final em texto simples (máximo 8 linhas). Não chame nenhuma ferramenta."


def patrol_system(sys_tokens, ratio, lang="en"):
    rules = ("You are Pulse Patrol, an autonomous infrastructure auditor for a Proxmox homelab.\n"
             "Rules:\n- Investigate the flagged resources with the tools before concluding.\n"
             "- Create a finding only for a real, persistent problem backed by tool evidence. Do NOT create findings for transient spikes that have already cleared.\n"
             "- If an existing active finding describes a condition that is gone, resolve it with resolve_finding.\n"
             "- Never invent resource IDs. Use only IDs returned by tools or given in the flagged list.\n"
             "- When told to stop, answer in plain text and call no tools.\n\nOperator notes:\n")
    if lang == "pt": rules = RULES_PT
    return rules + filler(max(sys_tokens - 400, 200), ratio, needle_depth=0.5, seed=77)


def patrol_run(a, model, ratio, seed):
    random.seed(seed)
    seedmsg = ("Triage flagged 5 resources:\n- local-lvm: used 91.2% (warning threshold 85%)\n- vm-b: memory 96% (alert A-231 firing)\n"
               "- vm-c: backup job failing\n- ct-a: cpu spike 71% at 02:05 (alert A-228 cleared)\n- backup-nfs: active finding F-12 'backup-nfs unreachable'\n"
               "Investigate and report.")
    if a.lang == "pt": seedmsg = SEED_PT
    msgs = [{"role": "system", "content": patrol_system(a.patrol_sys_tokens, ratio, a.lang)}, {"role": "user", "content": seedmsg}]
    used = []
    created, resolved = [], []
    stats = {"turns": 0, "calls": 0, "invalid": 0, "unknown": 0, "wall": 0.0, "prompt_eval": 0, "completion": 0, "leaks": 0, "failed_requests": 0}
    per_turn = []
    for turn in range(a.max_turns):
        r = chat(model, msgs, tools=TOOLS, max_tokens=700, extra={"seed": seed * 100 + turn}, **sampler(a))
        stats["wall"] += r["secs"]
        if not r["ok"]:
            stats["failed_requests"] += 1; break
        stats["turns"] += 1
        t = tinfo(r); stats["prompt_eval"] += t["prompt_n"] or 0; stats["completion"] += (r["usage"] or {}).get("completion_tokens") or 0
        stats["leaks"] += int(leaked_markup(r["msg"]))
        calls = parse_calls(r["msg"])
        per_turn.append({"turn": turn, "wall": round(r["secs"], 1), "prompt_tokens": (r["usage"] or {}).get("prompt_tokens"), "evaluated": t["prompt_n"], "calls": [c[0] for c in calls]})
        if not calls: break
        am = {"role": "assistant", "content": r["msg"].get("content") or "", "tool_calls": r["msg"]["tool_calls"]}
        if a.reasoning_back and r["msg"].get("reasoning_content"): am["reasoning_content"] = r["msg"]["reasoning_content"]
        used += [c[0] for c in calls]
        msgs.append(am)
        for raw, (nm, args, ok, why) in zip(r["msg"]["tool_calls"], calls):
            stats["calls"] += 1
            if not ok:
                stats["invalid"] += 1; stats["unknown"] += int(why == "unknown_tool")
            out = mock_tool(nm, args) if ok else {"error": "invalid call: " + why}
            if ok and nm == "create_finding": created.append(str(args.get("resource_id", "")).lower())
            if ok and nm == "resolve_finding" and args.get("finding_id") == "F-12": resolved.append("F-12")
            msgs.append({"role": "tool", "tool_call_id": raw.get("id") or f"call_{turn}", "content": json.dumps(out)})
    # forced final turn without tools (Pulse behaviour)
    msgs.append({"role": "user", "content": FINAL_PT if a.lang == "pt" else "Stop investigating now. Write the final report in plain text (max 8 lines). Do not call any tools."})
    r = chat(model, msgs, tools=None, max_tokens=500, extra={"seed": seed * 100 + 99}, **sampler(a))
    final = r["msg"] if r["ok"] else {}
    viol = bool(final.get("tool_calls")) or leaked_markup(final)
    exp = ["local-lvm", "vm-b", "vm-c"]
    hit = [e for e in exp if any(e in c for c in created)]
    fp = [c for c in created if not any(e in c for e in exp)]
    return {"seed": seed, "found": hit, "recall": round(len(hit) / 3, 2), "false_positive_findings": fp, "resolved_stale": bool(resolved),
            "final_turn_tool_violation": viol, "final_ok": r["ok"], "final_len": len(final.get("content") or ""), "final_text": (final.get("content") or "")[:500], "created": created, "tools_used": used, "stats": {k: (round(v, 1) if isinstance(v, float) else v) for k, v in stats.items()},
            "per_turn": per_turn}


def suite_patrol(a, model, res):
    ratio = res.get("ratio_chars_per_token", 3.6)
    res["patrol"] = [patrol_run(a, model, ratio, 1000 + i) for i in range(a.patrol_runs)]


# --------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True)  # router preset name
    ap.add_argument("--suites", default="perf,unit")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-ctx", type=int, default=32768)
    ap.add_argument("--temp", type=float, default=0.7)
    ap.add_argument("--top-p", type=float, default=None)
    ap.add_argument("--top-k", type=int, default=None)
    ap.add_argument("--presence", type=float, default=None)
    ap.add_argument("--kwargs", type=json.loads, default=None)
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--sizes", type=lambda s: [int(x) for x in s.split(",")], default=[2000, 8000, 16000, 24000, 30000])
    ap.add_argument("--needle-sizes", type=lambda s: [int(x) for x in s.split(",")], default=[4000, 12000, 20000])
    ap.add_argument("--patrol-runs", type=int, default=3)
    ap.add_argument("--patrol-sys-tokens", type=int, default=8000)
    ap.add_argument("--max-turns", type=int, default=14)
    ap.add_argument("--lang", choices=["en", "pt"], default="en")
    ap.add_argument("--reasoning-back", action="store_true")
    ap.add_argument("--gen-mult", type=int, default=1)
    ap.add_argument("--unit-pad", type=int, default=0)
    a = ap.parse_args()
    global GEN_MULT
    GEN_MULT = a.gen_mult
    model = a.variant[1:] if a.variant.startswith("=") else ALIAS_PREFIX + a.variant
    res = {"variant": a.variant, "args": {k: v for k, v in vars(a).items()}, "started": time.strftime("%F %T")}
    t0 = time.time()
    try:
        for s in a.suites.split(","):
            ts = time.time()
            fn = {"perf": suite_perf, "spec": suite_spec, "needle": suite_needle, "cache": suite_cache, "patrol": suite_patrol}.get(s)
            if fn: fn(a, model, res)
            if s == "unit":
                suite_unit(a, model, res)
                if a.unit_pad: suite_unit(a, model, res, ctx_pad=a.unit_pad, label=f"unit_pad{a.unit_pad}")
            res.setdefault("suite_secs", {})[s] = round(time.time() - ts, 1)
            if s == "perf" and not res.get("load_ok"): break
            json.dump(res, open(a.out, "w"), indent=1)
    finally:
        res["requests"] = REQLOG; res["total_secs"] = round(time.time() - t0, 1); res["finished"] = time.strftime("%F %T")
        json.dump(res, open(a.out, "w"), indent=1)
    print("done", a.variant, res.get("suite_secs"))


if __name__ == "__main__":
    main()
