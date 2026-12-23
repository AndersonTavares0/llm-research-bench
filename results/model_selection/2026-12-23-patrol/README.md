# Patrol and tool-call model selection, 2026-12-23

Report: [docs/benchmarks/model-selection-patrol.md](../../../docs/benchmarks/model-selection-patrol.md).

- `raw/`: one JSON per configuration and suite (`.sys.json`: timing, sampled VRAM, cgroup memory), identifiers pseudonymised.
- `summary.json`: scorer v1 and paired comparisons (`python analyze.py raw` writes it next to the raw files).
- `rescore-v2.json`: cut-run flags, failure classes and recall bounds (`python rescore.py raw`).
- `harness/`: the benchmark and driver scripts as run, pseudonymised.
- `ANALYSIS_PLAN.md`: plan written before the scores were read.
