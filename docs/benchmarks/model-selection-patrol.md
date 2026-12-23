# Model selection for patrol and tool calls on 4 GiB (2026-12-23)

Versão em português: [resumo](model-selection-patrol.pt-BR.md). File facts: [model catalogue](../catalog/model-catalog.md). Data and code: [`results/model_selection/2026-12-23-patrol/`](../../results/model_selection/2026-12-23-patrol/).

## Outcome

**Kept Qwen3.5-4B** (the production model). This is a decision to keep the incumbent, not a demonstration that it is the best:

- It had the best unit tool-call score (0.97 pooled) with no false-positive patrol finding.
- **Patrol recall does not rank the models.** The harness capped each turn at 700 tokens, which cut many runs (see Deviations). With 5 seeds, no recall difference survives correction.
- LFM3-1.7B is kept in the catalogue as **reserve**: promising (1.3 GB VRAM, about 1.6 times the generation speed of the control in the unit suite), but its Portuguese runs without thinking raised false-positive findings in 5 of 5 runs and some findings were created more than once; to be investigated.

All numbers below are **measured** on one machine on one day. Repeated queries in one run are descriptive observations, not independent hardware replicates.

## Results

| configuration | unit EN / PT | patrol recall EN | patrol recall PT | runs with false positive | invalid calls | p50 s | VRAM MiB |
|---|---|---|---|---|---|---|---|
| Qwen3.5-4B, production sampling (control) | 0.98 / 0.96 | 0.60 (3/5 cut) | 0.20 (0/5 cut) | 0/10 | 3 | 1.52 | 3569 |
| Qwen3.5-4B, temp 1.0 / top_p 0.95 | 0.98 / 0.94 | 0.67 (2/5 cut) | 0.33 (2/5 cut) | 0/10 | 4 | 1.69 | 3569 |
| control repeat, round two (EN patrol only) | 0.98 / 0.96 | 0.60 (2/5 cut) | - | 0/5 | 2 | 1.29 | 3569 |
| LFM3-1.7B, no thinking | 0.88 / 0.94 | 0.00 (5/5 cut) | 1.00 (0/5 cut) | 5/10 | 12 | 1.7 | 1259 |
| LFM3-1.7B, thinking | 0.93 / 0.89 | 0.80 (1/5 cut) | 0.40 (3/5 cut) | 3/10 | 0 | 3.5 | 1259 |
| LFM2.5-2.6B QAD | 0.86 / 0.82 | 0.07 (5/5 cut) | 0.00 (5/5 cut) | 0/10 | 2 | 2.57 | 1811 |
| Granite 4.2 3B | 0.84 / 0.93 | 0.00 (0/5 cut) | 0.00 (2/5 cut) | 0/10 | 0 | 1.6 | 2875 |
| NeoHorse-1-4B | 0.92 / 0.83 | 0.13 (3/5 cut) | 0.13 (5/5 cut) | 0/10 | 3 | 1.93 | 3567 |
| Qwen3.5-2B | 0.82 / 0.85 | 0.00 (3/5 cut) | 0.20 (1/5 cut) | 1/10 | 8 | 0.91 | 1561 |
| S5-nano | 0.81 / 0.81 | 0.27 (5/5 cut) | 0.00 (5/5 cut) | 0/10 | 2 | 2.28 | 3567 |
| Sharp-Spark X2.6 4B (provisional) | 0.83 / 0.17 | 0.13 (0/5 cut) | 0.00 (0/5 cut) | 0/10 | 2 | 1.03 | 3161 |
| Spark X2.6 1.7B (provisional) | 0.65 / 0.38 | - | - | - | 0 | 0.8 | 1481 |
| Tucano 3 4B | 0.51 / 0.68 | - | - | - | 5 | 2.12 | 3703 |
| Gemma 4 E4B QAT | 0.86 / 0.91 | 0.13 (1/5 cut) | 0.00 (1/5 cut) | 0/10 | 1 | 1.6 | 2905 |
| Gemma 4 E2B + draft | 0.94 / 0.81 | 0.00 (0/5 cut) | 0.00 (0/5 cut) | 0/10 | 0 | 0.69 | 1755 |

Recall is the fraction of the three real problems for which `create_finding` was called. "cut" counts runs with a response at the token cap or aborted after a truncated tool call. p50 is the median unit-suite request. VRAM was read at load or in the perf suite, not as a peak during patrol runs (other loads share the gateway).

![Recorded patrol recall and upper bound for cut runs](../../results/model_selection/2026-12-23-patrol/patrol-recall.png)

Figure: recorded recall (filled) and the value if every cut run had succeeded (open). The open circle is a bound, not an estimate.

## Statistics

Unit of analysis: the unit case (16; repeats and languages averaged) and the patrol seed (5; languages averaged). Exact paired sign-flip test, percentile bootstrap interval (20000 resamples, seed 20261222), Holm correction over all comparisons against the control of both rounds plus E4B-E2B. With 5 seeds the smallest possible two-sided p is 0.0625, so no patrol comparison can reach 0.05. The plan was written before round-one scores and extended before round-two scores were read ([ANALYSIS_PLAN.md](../../results/model_selection/2026-12-23-patrol/ANALYSIS_PLAN.md)). **Scorer v2, the failure classes and the bounds were fixed after seeing the data** and are exploratory.

| a (minus control, or minus E2B) | endpoint | n | difference | 95% interval | p | p Holm | reading |
|---|---|---|---|---|---|---|---|
| spark | unit | 16 | -0.469 | [-0.583, -0.344] | 0.0001 | 0.0024 | difference |
| spark | patrol_recall | 5 | -0.333 | [-0.700, +0.101] | 0.2500 | 1.0000 | inconclusive |
| e4b | unit | 16 | -0.083 | [-0.219, +0.042] | 0.2812 | 1.0000 | inconclusive |
| e4b | patrol_recall | 5 | -0.333 | [-0.700, +0.068] | 0.2500 | 1.0000 | inconclusive |
| e4b - e2b | unit | 16 | +0.010 | [-0.062, +0.104] | 1.0000 | 1.0000 | inconclusive |
| e4b - e2b | patrol_recall | 5 | +0.067 | [+0.000, +0.201] | 1.0000 | 1.0000 | inconclusive |
| lfm3 | unit | 16 | -0.062 | [-0.188, +0.000] | 1.0000 | 1.0000 | inconclusive |
| lfm3 | patrol_recall | 5 | +0.100 | [-0.200, +0.400] | 1.0000 | 1.0000 | inconclusive |
| lfm25 | unit | 16 | -0.125 | [-0.250, -0.031] | 0.1250 | 1.0000 | inconclusive |
| lfm25 | patrol_recall | 5 | -0.367 | [-0.700, -0.067] | 0.2500 | 1.0000 | inconclusive |
| granite | unit | 16 | -0.083 | [-0.250, +0.062] | 0.5000 | 1.0000 | inconclusive |
| granite | patrol_recall | 5 | -0.400 | [-0.700, -0.100] | 0.2500 | 1.0000 | inconclusive |
| spark17 | unit | 16 | -0.458 | [-0.604, -0.312] | 0.0001 | 0.0024 | difference |
| neohorse | unit | 16 | -0.094 | [-0.219, +0.000] | 0.2500 | 1.0000 | inconclusive |
| neohorse | patrol_recall | 5 | -0.266 | [-0.700, +0.101] | 0.3750 | 1.0000 | inconclusive |
| qwen2b | unit | 16 | -0.130 | [-0.286, -0.010] | 0.1250 | 1.0000 | inconclusive |
| qwen2b | patrol_recall | 5 | -0.300 | [-0.601, -0.033] | 0.2500 | 1.0000 | inconclusive |
| s5 | unit | 16 | -0.156 | [-0.344, +0.000] | 0.2500 | 1.0000 | inconclusive |
| s5 | patrol_recall | 5 | -0.266 | [-0.566, +0.101] | 0.2500 | 1.0000 | inconclusive |
| tucano | unit | 16 | -0.375 | [-0.573, -0.188] | 0.0039 | 0.0703 | inconclusive |

The only differences that survive correction are lower unit scores for both Spark files.

## Gemma 4 E2B vs E4B

| measure | E2B IQ4_XS + draft | E2B IQ4_XS, no draft | E4B QAT UD Q4_K_XL |
|---|---|---|---|
| unit score (EN+PT) | 0.875 | not run | 0.885 |
| patrol recall (EN+PT) | 0.000 | not run | 0.067 |
| p50 request, unit suite (s) | 0.69 | not run | 1.6 |
| generation tok/s at 16k prompt | 14.5 | 24.6 | 15.3 |
| prefill tok/s at 16k prompt | 287 | 294 | 206 |
| VRAM MiB | 1755 | 1535 | 2905 |

E4B minus E2B: unit +0.010 (95% -0.062 to +0.104), patrol recall +0.067 (+0.000 to +0.201); both **inconclusive** on quality. E2B with its draft answered faster and used less VRAM. The two differ in more than size (IQ4_XS with a draft against a QAT file without one), so this compares the two files as they would be served.

## Scorer check

- Zero-recall runs were read by hand. The scorer matched resource identifiers correctly; a zero means `create_finding` was not called for any of the three resources. Several reports name the problems in text only, and some state that a finding was created when no call was made (seen in control runs in EN and PT).
- LFM3 Portuguese runs: the findings on the cleared CPU spike and on the stale backup share are real false positives under the written rules, not a scorer error. Duplicate findings are not penalised by either scorer version.
- `--lang pt` translates the patrol rules, the triage message, the final instruction, the unit system line and the unit prompts. Tool names, descriptions, enums, tool results and the filler notes stay in English. The PT rules and seed message carry the same content as the EN ones.
- v1 scores are unchanged ([summary.json](../../results/model_selection/2026-12-23-patrol/summary.json)); v2 adds cut flags and bounds ([rescore-v2.json](../../results/model_selection/2026-12-23-patrol/rescore-v2.json)).

Why Qwen3.5-4B runs did not reach full recall:

| Qwen3.5-4B set | complete | reports in text never creates | loop to turn limit | aborted after cut tool call | text report cut at cap | creates only some | no tool use |
|---|---|---|---|---|---|---|---|
| qwenA-r2.patrol-en | 1 | 1 | 1 | 2 | 0 | 0 | 0 |
| qwenA.en | 0 | 1 | 1 | 3 | 0 | 0 | 0 |
| qwenA.pt | 1 | 3 | 1 | 0 | 0 | 0 | 0 |
| qwenB.en | 2 | 1 | 0 | 2 | 0 | 0 | 0 |
| qwenB.pt | 1 | 1 | 1 | 2 | 0 | 0 | 0 |

## Method

- **Hardware:** GTX 1050 Ti 4 GiB (driver 580.173.02), inside a container with 2500 MiB memory limit; the server shares a priority gateway with other clients.
- **Server:** llama.cpp router build b12033 (official CUDA container image), `--models-max 1`, `--jinja`; preset values: ctx 32768, KV q4_0/q4_0, parallel 1, batch 512, ubatch 256, 4 threads, cache-ram 0, fit-target 256, 99 GPU layers. Served chat template from each GGUF.
- **Cases:** 16 single-turn unit cases and one patrol scenario with mock tools and synthetic data (about 8k tokens of operator notes, 3 real problems, 1 cleared spike, 1 stale finding). The definitions are in [`harness/bench_20261222.py`](../../results/model_selection/2026-12-23-patrol/harness/bench_20261222.py).
- **Repeats:** unit 3 per case and language; patrol seeds 1000-1004 per language; at most 12 turns, 700 tokens per turn (2800 with thinking), then one forced final answer without tools.
- **Sampling:** see [run configurations](../catalog/model-catalog.md#run-configurations-measured-on-2026-12-23).
- **Commands:** `bench_20261222.py --variant <preset> --max-ctx 32768 --max-turns 12 --suites unit,patrol --reps 3 --patrol-runs 5 --lang en|pt` plus sampling flags; drivers in [`harness/`](../../results/model_selection/2026-12-23-patrol/harness/) (published for the record, with identifiers pseudonymised; not runnable as is).
- **Analysis:** `python analyze.py raw` and `python rescore.py raw` in the results folder.
- **Publication:** host and guest identifiers are pseudonymised, server log excerpts and command lines with paths are removed.

## Deviations, failures and limits

1. **700-token cap per turn** cut reports and tool-call JSON. A truncated call was replayed in the history, the server answered HTTP 500 and the run ended without a final report. This affects recall of several models, Qwen included.
2. The harness paused for the periodic production job at a minute window that was out of date, so some latencies may include contention. The GPU is shared; VRAM peaks in the `.sys.json` files can include other models.
3. Gemma E2B was added at the requester's request before any score existed; NeoHorse and Qwen3.5-2B used the better control sampling of round one (B).
4. The control repeat used the same seeds, so it checks reproducibility, not run-to-run variation. EN patrol recall was 0.60 both times.
5. Spark X2.6 1.7B and Tucano skipped the patrol suite under the stopping rule.
6. **All Spark results are provisional:** build b12033 lacks the GELU fix (llama.cpp pull request 34431), and Sharp-Spark is a third-party file with a changed chat template.
7. One synthetic scenario; results do not generalise to other patrol content or to real incidents. No security testing is part of this record.
