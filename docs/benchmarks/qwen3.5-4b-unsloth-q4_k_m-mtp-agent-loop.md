# Qwen3.5-4B (Unsloth Q4_K_M with embedded MTP): agent loop, prompt and language (2026-12-23)

Data and code: [`results/model_selection/2026-12-23-qwen3.5-4b-unsloth-q4_k_m-mtp-agent-loop/`](../../results/model_selection/2026-12-23-qwen3.5-4b-unsloth-q4_k_m-mtp-agent-loop/). Earlier rounds: [model selection](model-selection-patrol.md).

**Correction (2026-12-24):** other clients used the server during 12 of the 96 runs. See [Contaminated runs](#contaminated-runs).

## Outcome

- **A final JSON-schema request recovers what tool calls miss.** Over 96 runs, recall rose by +0.31 (95% interval +0.21 to +0.42, resampling the 16 seeds; higher in 14 seeds, lower in none). In the `en` arm: 0.60 by `create_finding` calls, 0.98 by the JSON request.
- **No prompt or language variant is a clear winner.** None met the rule set before the run.
- Runtime unchanged: llama.cpp b12033, ctx 32768, KV q4_0, draft-MTP n-max 2, temperature 0.7, top_p 0.8, top_k 20, thinking off.

## What was compared

Six arms, 16 seeds (1000-1015), one synthetic patrol scenario with mock tools (3 real problems, 1 cleared spike, 1 stale finding). At most 12 turns of 2048 tokens. Every run then asked for a JSON conclusion per resource. See [PLAN.md](../../results/model_selection/2026-12-23-qwen3.5-4b-unsloth-q4_k_m-mtp-agent-loop/PLAN.md).

## Results (measured)

| arm | recall, tool calls | false positives, tool calls | recall, JSON | false positives, JSON | runs at turn limit | median wall s |
|---|---|---|---|---|---|---|
| en | 0.60 | 4 | 0.98 | 3 | 4 | 175 |
| pt | 0.38 | 1 | 0.98 | 1 | 6 | 198 |
| en-pt (English, report in Portuguese) | 0.60 | 4 | 0.98 | 6 | 9 | 213 |
| en-act (act and checklist rules) | 0.92 | 7 | 0.98 | 5 | 1 | 166 |
| en-verify (one verification turn) | 0.75 | 4 (12 duplicates) | 1.00 | 1 | 7 | 232 |
| en-compact (short series in tool results) | 0.77 | 6 | 0.98 | 6 | 4 | 179 |

False positives are counts over 16 runs; every one was a new finding for the stale backup share.

Paired differences in tool-call recall against `en` (exact sign-flip, Holm over 5):

| arm | difference | 95% interval | p | p Holm |
|---|---|---|---|---|
| pt | -0.23 | -0.56 to +0.10 | 0.29 | 1 |
| en-pt | 0.00 | -0.31 to +0.31 | 1 | 1 |
| en-act | +0.31 | +0.08 to +0.56 | 0.047 | 0.23 |
| en-verify | +0.15 | 0.00 to +0.33 | 0.25 | 1 |
| en-compact | +0.17 | -0.15 to +0.48 | 0.41 | 1 |

`en-act` is **inconclusive**: its interval excludes zero before correction, it does not survive correction, and it added 3 false positives (the rule allowed 1). JSON recall is at the ceiling in all arms, so this scenario cannot separate the arms on that route.

## Observations

- Zero recall in tool calls is usually a loop (the same alert or finding queried until the turn limit) or a report in prose without any call. At seed 1014, `en`, `en-verify` and `en-compact` looped identically; no response hit the token cap and no request failed, so this is model behaviour. The verification turn never ran there, because it only follows a turn without tool calls.
- Portuguese: final reports were Portuguese in 16 of 16 runs in `pt` and `en-pt`. `en-pt` kept the English tool-call recall but took longer.
- Some final reports state that the stale finding was resolved when no call was made. Actions must be read from tool calls, not from prose. Not counted systematically.

## Limits

- One synthetic scenario; 16 seeds; the seeds control sampling only.
- The mock answered an unknown alert id with the record of another alert, which may have fed loops. Fixed for later stages, so later results are not directly comparable.
- The JSON request names the decision per resource, which is itself a form of checklist; it needs a program that controls the agent loop.
- The false positive (stale finding recorded again) is not solved by the JSON step.

## Contaminated runs

Other clients sent requests to the same server during 12 of the 96 runs, including all six arms at seed 1000. They were **not repeated**; the original data and tables above are unchanged. List: [contaminated-runs.json](../../results/model_selection/2026-12-24-qwen3.5-4b-unsloth-q4_k_m-mtp-runtime-safety-confirm/contaminated-runs.json).

| against `en` | with all runs | without contaminated runs |
|---|---|---|
| JSON minus tool recall, pooled | +0.31, 96 runs | +0.30, 84 runs |
| en-act, tool recall | +0.31, p 0.047, Holm 0.23 | +0.29, p 0.094, Holm 0.47 |
| en-compact, tool recall | +0.17 | +0.06 |
| pt, tool recall | -0.23 | -0.14 |
| wall s: pt / en-pt / en-verify | +43 / +61 / +52 | +30 / +28 / +42 (pt: Holm 0.051) |

No conclusion flips: the JSON step still recovers what tool calls miss, and no arm passes the rule. The evidence for `en-act` and the slowness of `pt` are weaker than first written.
