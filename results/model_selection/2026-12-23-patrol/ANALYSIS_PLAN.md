# Analysis plan (written 2026-12-23T01:06:39Z, before any score of this round was produced)

Disclosure: an earlier round's control results (unit 0.938, Portuguese) had been read while inspecting the harness.

Configurations: A = Qwen3.5-4B (production preset, temp 0.7 / top-p 0.8 / top-k 20), the pre-declared control;
B = same model at 1.0/0.95/20; Spark X2.6 4B (1.0/0.95); Gemma 4 E4B QAT (1.0/0.95/64); Gemma 4 E2B with its MTP draft (1.0/0.95/64).
E2B was added at the requester's demand, before any score existed. Thinking off. ctx 32768 for all.

Same 16 unit cases x 3 repeats and 5 patrol seeds, in English and Portuguese, for every configuration.

Unit of analysis: the unit case (16) and the patrol seed (5). Repeats and languages are averaged within a case/seed.

Confirmatory family (Holm-corrected, two-sided, 6 tests): Spark-A, E4B-A, E4B-E2B, each on unit score and patrol recall.
Test: exact paired sign-flip permutation; interval: percentile cluster bootstrap over cases/seeds (20000 resamples, seed 20261222), 95%, unadjusted.
An interval that includes zero and also differences of practical size is reported as inconclusive, not as equal.
Everything else (E2B-A, B-A, EN vs PT, thinking on, latency, throughput) is exploratory.

Acceptance criteria to replace the control: patrol recall >= control + 0.15; unit >= 0.93 (EN and PT pooled);
zero invalid calls; at most 1 false-positive finding over all patrol runs of the configuration; VRAM <= 3700 MiB; p50 request latency (unit suite) <= control.
No repeats are added and no case is dropped after seeing results. With 16 cases and 5 seeds, power is low (5 seeds: smallest two-sided exact p = 0.0625).

## Addendum - round two and Portuguese summary test (written 2026-12-23T02:05:45Z; no round-one or round-two score had been read)

Note on Spark: the tested file is a third-party quantisation (peculiar-ragdoll: changed chat template that force-appends a terseness prompt, own importance matrix). Its chat template was read from the GGUF metadata before the round-one quality runs (after the smoke test); nothing suspicious. llama.cpp b12033 lacks the Spark GELU fix, so every Spark result is provisional.

Round two, in order: control repeat (drift check), LFM3-1.7B, LFM2.5-2.6B, Granite 4.2 3B, Spark-X2.6-1.7B, NeoHorse-1-4B, Qwen3.5-2B, then S5-nano and Tucano 3 4B. Same cases, seeds, languages, repeats (3 unit, 5 patrol) and ctx 32768. Vendor-recommended sampling per model. Thinking off; thinking on is a separate, labelled, exploratory mode.
Stopping rule: after smoke test and unit suite, a model skips the patrol suite if unit is below 0.80 in both languages, or it has more than 4 invalid calls plus failed requests (server rejected the generated tool call) over both unit runs (of 96 requests), or its tool calls are not parsed (reported as parser/template failure, not model failure). Partial results are reported.
Drift check: control repeat unit EN+PT and patrol EN; a difference from round one is reported, and round-two models are compared with the round-one control with that caveat.
Confirmatory family for round two: each round-two model (thinking off) minus control A, on unit score and patrol recall. Holm correction is applied jointly over every confirmatory comparison against the control from both rounds (round-one values are re-reported with the joint correction); E4B-E2B stays in the round-one family.
Acceptance criteria unchanged.

## Portuguese summary test (exploratory, outside the acceptance criteria)
Six synthetic cases fixed in cases.json, script score_summaries.py fixed, both written before any model was run on them. 3 repeats per case, thinking off, vendor sampling. Descriptive only.
