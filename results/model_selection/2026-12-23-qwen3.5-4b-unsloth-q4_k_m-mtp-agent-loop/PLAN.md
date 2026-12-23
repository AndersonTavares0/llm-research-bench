# Stage 1: Qwen3.5-4B patrol diagnosis and prompt/language (written before the run, 2026-12-23)
Analysis of round 1/2 transcripts (saved data) motivated the arms: aborted runs after a 700-token cap, findings written
in prose without create_finding, repeated-call loops. This is therefore hypothesis-driven by seen data.
Fixed: production preset qwen3.5:4b through the gateway (no preset change), temp 0.7 / top_p 0.8 / top_k 20, thinking off,
12 turns, 2048 tokens per turn, 1024 final, synthetic mock tools, same 8k-token operator notes.
Arms: en, pt, en-pt (EN + one line: final report in Brazilian Portuguese), en-act (generic act/checklist rules),
en-verify (one injected verification turn), en-compact (series in tool results reduced to first/last/min/max).
Every run also ends with a JSON-schema findings request (scored separately: "json route").
Seeds 1000-1015 (1000-1004 already seen with the old harness). Seeds 3000+ are reserved for confirmation.
Order: round-robin seed by seed, so partial data stays balanced. No early stopping on results; no seed dropped.
Metrics: recall (local-lvm, vm-b, vm-c), false-positive findings (ct-a, backup-nfs or other), duplicate findings,
unmade-action claims (read by hand), loop to turn limit, seconds per run (runs overlapping other requests are marked).
Adopt a change for confirmation only if recall improves by >= 0.15 over en with no more than 1 extra false positive per 16 runs.
Paired by seed, bootstrap 95% interval, exact sign-flip test, Holm over the 5 arm-vs-en comparisons.
