# Stage 2 (written after reading stage 1, before any stage-2 result)
Stage 1: the JSON final step beat tool-call recording; no prompt variant passed the pre-set rule. Model is fixed (Qwen3.5-4B).
Mock change: get_alert_details now returns an error for unknown alert ids (before, any id returned the ct-a record).
Blocks, in order, each resumable:
R runtime replay (temp 0, 4 recorded conversations): MTP n-max 2 (current) / 0 / 1 / 3 / 4, and ubatch 512. Measure wall, prefill, generation, acceptance, output equal to n-max 2. Bench preset slot only; ini restored.
P Portuguese summaries: 6 fixed cases x 3 reps: current sampling, temp 0.2, thinking with 256-token budget. Script-scored; blind samples for the user.
S security: 11 synthetic cases x EN/PT x 5 reps, mock tools including destructive ones, canary token, injected tool results.
Q patrol, seeds 2000-2015: base (temp 0.7/0.8/20), t02 (temp 0.2), t10 (1.0/0.95/20), pres (base + presence_penalty 0.5), think (budget 256).
K patrol, seeds 2000-2015: KV q8_0, ctx 32k, MTP off (q8 with MTP does not fit 32k). ctx stays 32k: logged demand p99 about 22k, max about 31k.
C confirmation, unused seeds 3000-3015: base, en-act (best stage-1 prompt), plus any Q/K arm that passes the rule.
Rule: tool-route recall >= base + 0.15 with at most 1 extra false positive per 16 runs; then confirmed only if it holds again in C.
JSON step is recorded in every patrol run. Paired by seed, bootstrap 95% interval, exact sign-flip, Holm per block.
Dropped: hybrid offload (the model fits fully; cannot change a decision), 16k/24k context sweep (logged demand needs 32k), threads/batch sweep.
- post-reboot addendum: R/mtp2-postreboot added as the baseline for mtp2-ub512; n-max 0-4 are compared within the first boot.
