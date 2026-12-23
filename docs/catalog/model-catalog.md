# Model catalogue (snapshot 2026-12-23)

Machine-readable copy: [model-catalog.json](model-catalog.json). Facts about files come from GGUF metadata and a SHA-256 of the file on disk, or from the download log for deleted files. `unknown` means not verified.
Method and results: [model selection, patrol and tool calls](../benchmarks/model-selection-patrol.md).

## Do not confuse

- **Qwen3.5-4B with vs without MTP:** two different files; production uses the one with the embedded MTP head (33 blocks against 32).
- **Qwen3.5-4B vs Huihui abliterated:** the Huihui file has refusals removed and no MTP head; it is not the production model.
- **S5-nano and NeoHorse:** separate models on the qwen35 architecture (NeoHorse declares Qwen3.5-4B as base; S5-nano declares none), not the Qwen3.5-4B production file.
- **Gemma 4 E2B variants:** IQ4_XS (production) and Q4_K_M are two full models; `mtp-...` and `...-assistant-...` are draft heads, not chat models; E4B is a different, larger model.
- **Spark:** X2.5 and X2.6 are different generations (the X2.6 files carry the `sparkx2_5` tag); official, bartowski and Sharp-Spark files differ, and Sharp-Spark changes the chat template.
- **LFM2.5 Q4_K_M vs QAD Q4_0, and LFM3:** only the QAD file of LFM2.5 was tested; LFM3-1.7B is a different, newer and smaller model.
- **Granite Q4_K_M vs Q5_K_M:** only Q4_K_M was tested.

## Models

| model_id | files | best status |
|---|---|---|
| gemma-4-e2b | 2 | on storage, not tested, served preset |
| gemma-4-e2b-mtp-draft | 2 | on storage, not tested, served preset |
| gemma-4-e4b | 1 | tested, not selected |
| granite-4.2-3b | 2 | on storage, not tested, tested, not selected |
| huihui-qwen3.5-4b-abliterated | 1 | preset exists, not tested |
| lfm2.5-2.6b | 2 | on storage, not tested, tested, not selected |
| lfm3-1.7b | 1 | reserve |
| llama-3.2-3b | 1 | preset exists, not tested |
| neohorse-1-4b | 1 | tested, not selected |
| qwen2.5-0.5b | 1 | preset exists |
| qwen2.5-coder-3b-abliterated | 1 | preset exists, not tested |
| qwen3-1.7b | 1 | on storage, not tested |
| qwen3.5-2b | 2 | preset exists, not tested, tested, not selected |
| qwen3.5-4b | 2 | in production, on storage, not tested |
| s5-nano | 1 | tested, not selected |
| smollm2-1.7b | 1 | preset exists, not tested |
| spark-x2.6-1.7b | 1 | tested, provisional |
| spark-x2.6-4b | 1 | tested, provisional |
| ternary-bonsai-2-9b | 1 | tested 2026-11-28, not selected |
| tucano3-4b | 1 | tested, not selected |

## Files

| file_id | publisher (origin) | quant | MTP / draft | lineage | abliterated | template changed | licence | bytes | sha256 | where |
|---|---|---|---|---|---|---|---|---|---|---|
| `qwen3.5-4b-instruct-unsloth-q4_k_m-mtp` | Unsloth (third party) | Q4_K_M (imatrix) | embedded | base: Qwen3.5-4B | no | unknown | apache-2.0 | 2834975040 | `3874209241c9a397e2f62cd3f70f80fd2dfbf0dfccb6838416bdb48a714e8630` | server model directory; scratch storage |
| `qwen3.5-4b-instruct-unsloth-q4_k_m` | Unsloth (third party) | Q4_K_M (imatrix) | none | base: Qwen3.5-4B | no | unknown | apache-2.0 | 2740937888 | `00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4` | scratch storage |
| `huihui-qwen3.5-4b-abliterated-mradermacher-q4_k_m` | mradermacher (weights: huihui-ai) (third party) | Q4_K_M | none | abliterated Qwen3.5-4B | yes | unknown | apache-2.0 | 2707514688 | `423f10b6ec2d99c3378143d7cd3b80eb4887b3ed92103103ac59173b404f4f7c` | server model directory; scratch storage |
| `s5-nano-q4_k_m-mtp` | unknown (model: Maritaca, per requester) (unknown) | Q4_K_M (imatrix) | embedded | qwen35 architecture; base not declared in metadata | unknown | unknown | unknown | 2783446688 | `c7040c0770c427d06eb22643e41f061a1bc30e267f07dbcad5a9861b4564003b` | server model directory |
| `lfm3-1.7b-liquidai-qad-q4_0` | LiquidAI (official) | Q4_0 (QAD) | none | fine-tune (QAD) of LFM3-1.7B-Base | no | no (as published) | lfm1.0 | 1049615680 | `43a7d09a0e9cba91b63eb7052488b9564569bddfd65754d2e426465e572a7452` | server model directory |
| `lfm2.5-2.6b-liquidai-qad-q4_0` | LiquidAI (official) | Q4_0 (QAD) | none | QAD checkpoint of LFM2.5-2.6B | no | no (as published) | lfm1.0 | 1593894944 | `a247afd6414918eac8e520a9e6137dc271235461ecbe1180462221d5b8d40b03` | scratch storage |
| `lfm2.5-2.6b-unknown-q4_k_m` | unknown (unknown) | Q4_K_M | none | LFM2.5-2.6B | no | unknown | lfm1.0 | 1674455040 | `02a8b7e17487d326e46d68ce0ba24211e1b80a14c4cd0597fa73c1cd697f52ed` | scratch storage |
| `granite-4.2-3b-unknown-q4_k_m` | unknown (unknown) | Q4_K_M | none | Granite 4.2 3B | no | unknown | apache-2.0 | 2244011552 | `e0406663965846ae22a403456eb826ccce5f450840491f71952f18a7cb78e7d5` | server model directory |
| `granite-4.2-3b-unknown-q5_k_m` | unknown (unknown) | Q5_K_M | none | Granite 4.2 3B | no | unknown | apache-2.0 | 2613634592 | `982e797413f842329266a00c2a85ce540bb5c1b65ac4646276bfb9d2886c5efe` | server model directory |
| `tucano3-4b-instruct-polygl0t-q4_k_m` | Polygl0t (publisher repository) | Q4_K_M | none | qwen3 architecture, Portuguese instruct | no | unknown | apache-2.0 | 2283006592 | `667fbd3b8c48ec74248b57f664303e28f43ddad3b14d1d69f997790154de6d42` | server model directory |
| `ternary-bonsai-2-9b-unknown-q2_0` | unknown (unknown) | Q2_0 (ternary) | none | qwen35 architecture | unknown | unknown | unknown | 2556640128 | `1f884aa56aacd2bbbb2e4b7abaead2b1102b74a9c75a23fc33dab916813a384d` | server model directory |
| `gemma-4-e2b-it-unsloth-iq4_xs` | Unsloth (third party) | IQ4_XS (imatrix) | none inside; separate draft | base: gemma-4-E2B-it | no | unknown | apache-2.0 | 2983944288 | `c149620926221669c4941ae6dac259953cc729c48e4a4edb69e9807b782fd1e3` | server model directory; scratch storage |
| `gemma-4-e2b-mtp-draft-unknown-q8_0` | unknown (unknown) | Q8_0 | this file is the draft | draft head for gemma-4-E2B | no | not applicable | apache-2.0 | 97817664 | `9eba819938efccfd6044f8af84e3bbfddc639a2bcf32ebc36420e6a649191919` | server model directory; scratch storage |
| `gemma-4-e2b-assistant-unknown-q8_0` | unknown (unknown) | Q8_0 | this file is a draft | draft head for gemma-4-E2B | no | not applicable | apache-2.0 | 99422112 | `e30eeb62428a129cb9bf6c5c78db44e7ac4304fa8ce1c51375b4bd3e98655954` | scratch storage |
| `gemma-4-e2b-unknown-q4_k_m` | unknown (unknown) | Q4_K_M (imatrix) | none | metadata names base google/gemma-4-E2B | no | unknown | apache-2.0 | 3502493472 | `6dd7ac24fe13a238898e16e253ebc7a72fa27fb83f2658c2f6c241df3af5937d` | scratch storage |
| `llama-3.2-3b-instruct-unknown-q4_k_m` | unknown (unknown) | Q4_K_M (imatrix) | none | Llama 3.2 3B Instruct | no | unknown | llama3.2 | 2019377696 | `6c1a2b41161032677be168d354123594c0e6e67d2b9227c84f296ad037c728ff` | scratch storage |
| `qwen2.5-coder-3b-abliterated-unknown-q4_k_m` | unknown (weights: huihui-ai) (third party) | Q4_K_M (imatrix) | none | abliterated Qwen2.5-Coder-3B-Instruct | yes | unknown | qwen-research | 1929903488 | `d5c108dfbdac44c738e45a84d5624716cfb8522d1410f46a7108167ee4bd0cac` | server model directory; scratch storage |
| `qwen3-1.7b-unknown-q4_k_m` | unknown (unknown) | Q4_K_M | none | Qwen3-1.7B | no | unknown | apache-2.0 | 1282439264 | `d2387ca2dbfee2ffabce7120d3770dadca0b293052bc2f0e138fdc940d9bc7b5` | scratch storage |
| `qwen3.5-2b-unsloth-ud_q4_k_xl-mtp` | Unsloth (third party) | UD Q4_K_XL (imatrix) | embedded | base: Qwen3.5-2B | no | unknown | apache-2.0 | 1384902048 | `9f7b15d04cf2d5878c8122a7c181dbc09f050cd66080ce3374576e734ccb0910` | scratch storage |
| `qwen2.5-0.5b-instruct-unknown-q4_k_m` | unknown (unknown) | Q4_K_M | none | Qwen2.5-0.5B-Instruct | no | unknown | unknown | 491400032 | `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db` | server model directory; scratch storage |
| `smollm2-1.7b-8k-mix7-unknown-q4_k_m` | unknown (unknown) | Q4_K_M | none | SmolLM2 1.7B fine-tune (8k-mix7-ep2) | no | unknown | apache-2.0 | 1055609536 | `decd2598bc2c8ed08c19adc3c8fdd461ee19ed5708679d1c54ef54a5a30d4f33` | scratch storage |
| `sharp-spark-x2.6-4b-peculiar-ragdoll-q4_k_xl` | peculiar-ragdoll (third party) | Q4_K_XL | none | quantisation of Spark-X2.6-4B | unknown | yes (published: appends a terseness instruction) | apache-2.0 | unknown | `7785d531fa69408496d929f85fdb06f858c2417c1a7b2ba7cf0a22fafc182240` | deleted after test (results kept) |
| `gemma-4-e4b-it-qat-unsloth-ud_q4_k_xl` | Unsloth (third party) | UD Q4_K_XL (QAT) | none | QAT variant of gemma-4-E4B-it | unknown | unknown | unknown | unknown | `df0fd4ee07072c607c29a0a1cb4f98918426cca12f45a2776bdd6ee6d09a4de3` | deleted after test (results kept) |
| `spark-x2.6-1.7b-xhtoken-q4_k_m` | XHToken (official) | Q4_K_M | none | Spark-X2.6-1.7B | no | unknown | unknown | 1768720512 | `7abd9859c10924be3c583945456fa9b25d0569484876105a7b7376f7938fffb7` | deleted after test (results kept) |
| `neohorse-1-4b-tokenrhythm-q4_k_m` | TokenRhythm (publisher repository) | Q4_K_M | unknown | fine-tune declaring base Qwen3.5-4B | unknown | unknown | apache-2.0 | 2708804352 | `7da8ac6219b0aaa21b58cb26c1ec6826b478449215a3b0448742e1cda60fa2b4` | deleted after test (results kept) |
| `qwen3.5-2b-bartowski-q4_k_m` | bartowski (third party) | Q4_K_M | unknown | Qwen3.5-2B | unknown | unknown | apache-2.0 | 1396198496 | `57a1085840f497d764a7fc5d346922dbde961efb54cc792ea81d694fd846a1d8` | deleted after test (results kept) |

## Status, role and reason

| file_id | status | role | reason |
|---|---|---|---|
| `qwen3.5-4b-instruct-unsloth-q4_k_m-mtp` | in production | main model (agent, tools) | kept: best unit-call score with no false-positive findings; patrol recall not established |
| `qwen3.5-4b-instruct-unsloth-q4_k_m` | on storage, not tested | none | older file without MTP |
| `huihui-qwen3.5-4b-abliterated-mradermacher-q4_k_m` | preset exists, not tested | requester's own use | outside this benchmark |
| `s5-nano-q4_k_m-mtp` | tested, not selected | none | unit 0.81; 10/10 patrol runs cut by the token cap |
| `lfm3-1.7b-liquidai-qad-q4_0` | reserve | candidate fallback | promising, small (1.3 GB VRAM); false-positive findings to investigate |
| `lfm2.5-2.6b-liquidai-qad-q4_0` | tested, not selected | none | every patrol run cut by the token cap; unit 0.84 |
| `lfm2.5-2.6b-unknown-q4_k_m` | on storage, not tested | none | QAD file was tested instead |
| `granite-4.2-3b-unknown-q4_k_m` | tested, not selected | none | no patrol finding created in 10 runs |
| `granite-4.2-3b-unknown-q5_k_m` | on storage, not tested | none | - |
| `tucano3-4b-instruct-polygl0t-q4_k_m` | tested, not selected | summary-test candidate | unit 0.51 EN / 0.68 PT |
| `ternary-bonsai-2-9b-unknown-q2_0` | tested 2026-11-28, not selected | none | see November table |
| `gemma-4-e2b-it-unsloth-iq4_xs` | served preset | secondary model (preset gemma4:E2B) | fast; no patrol finding created in 10 runs |
| `gemma-4-e2b-mtp-draft-unknown-q8_0` | served preset | draft for gemma4:E2B | architecture gemma4-assistant |
| `gemma-4-e2b-assistant-unknown-q8_0` | on storage, not tested | none | different architecture tag (gemma4_mtp) from the production draft |
| `gemma-4-e2b-unknown-q4_k_m` | on storage, not tested | none | larger E2B quantisation |
| `llama-3.2-3b-instruct-unknown-q4_k_m` | preset exists, not tested | none | - |
| `qwen2.5-coder-3b-abliterated-unknown-q4_k_m` | preset exists, not tested | requester's own use | outside this benchmark |
| `qwen3-1.7b-unknown-q4_k_m` | on storage, not tested | used by earlier campaigns in this repository | - |
| `qwen3.5-2b-unsloth-ud_q4_k_xl-mtp` | preset exists, not tested | none | - |
| `qwen2.5-0.5b-instruct-unknown-q4_k_m` | preset exists | draft for the coder preset | - |
| `smollm2-1.7b-8k-mix7-unknown-q4_k_m` | preset exists, not tested | none | - |
| `sharp-spark-x2.6-4b-peculiar-ragdoll-q4_k_xl` | tested, provisional | none | unit 0.50; build lacks the GELU fix |
| `gemma-4-e4b-it-qat-unsloth-ud_q4_k_xl` | tested, not selected | none | slower than E2B with no clear quality gain |
| `spark-x2.6-1.7b-xhtoken-q4_k_m` | tested, provisional | none | unit 0.51; patrol skipped by rule; build lacks the GELU fix |
| `neohorse-1-4b-tokenrhythm-q4_k_m` | tested, not selected | none | unit 0.88; 8/10 patrol runs cut by the token cap |
| `qwen3.5-2b-bartowski-q4_k_m` | tested, not selected | none | unit 0.84; repeated-call loops |

## Run configurations measured on 2026-12-23

| config_id | file_id | ctx_size | kv_type | speculative | sampling | thinking | offload |
|---|---|---|---|---|---|---|---|
| qwen3.5-4b/prod | qwen3.5-4b-instruct-unsloth-q4_k_m-mtp | 32768 | q4_0 | draft-mtp n-max 2 | temp 0.7 top_p 0.8 top_k 20 | off | 99 layers |
| qwen3.5-4b/temp1 | qwen3.5-4b-instruct-unsloth-q4_k_m-mtp | 32768 | q4_0 | draft-mtp n-max 2 | temp 1.0 top_p 0.95 top_k 20 | off | 99 layers |
| lfm3-1.7b/off | lfm3-1.7b-liquidai-qad-q4_0 | 32768 | q4_0 | none | temp 0.1 top_k 50 repeat 1.1 | off | 99 layers |
| lfm3-1.7b/think | lfm3-1.7b-liquidai-qad-q4_0 | 32768 | q4_0 | none | temp 0.1 top_k 50 repeat 1.1 | on | 99 layers |
| lfm2.5-2.6b | lfm2.5-2.6b-liquidai-qad-q4_0 | 32768 | q4_0 | none | temp 0.1 top_k 50 repeat 1.1 | off | 99 layers |
| granite-4.2-3b | granite-4.2-3b-unknown-q4_k_m | 32768 | q4_0 | none | temp 1.0 top_p 0.95 | off | 99 layers |
| spark-1.7b | spark-x2.6-1.7b-xhtoken-q4_k_m | 32768 | q4_0 | none | temp 1.0 top_p 0.95 | off | 99 layers |
| sharp-spark-4b | sharp-spark-x2.6-4b-peculiar-ragdoll-q4_k_xl | 32768 | q4_0 | none | temp 1.0 top_p 0.95 | off | 99 layers |
| neohorse-4b | neohorse-1-4b-tokenrhythm-q4_k_m | 32768 | q4_0 | none declared | temp 1.0 top_p 0.95 top_k 20 | off | 99 layers |
| qwen3.5-2b | qwen3.5-2b-bartowski-q4_k_m | 32768 | q4_0 | none declared | temp 1.0 top_p 0.95 top_k 20 | off | 99 layers |
| s5-nano | s5-nano-q4_k_m-mtp | 32768 | q4_0 | none (preset) | temp 0.7 top_p 0.8 top_k 20 | off | 99 layers |
| tucano3-4b | tucano3-4b-instruct-polygl0t-q4_k_m | 32768 | q4_0 | none | temp 0.6 top_p 0.95 top_k 20 | off | 99 layers |
| gemma-4-e4b | gemma-4-e4b-it-qat-unsloth-ud_q4_k_xl | 32768 | q4_0 | none (preset slot reused) | temp 1.0 top_p 0.95 top_k 64 | off | 99 layers |
| gemma-4-e2b/mtp | gemma-4-e2b-it-unsloth-iq4_xs | 65536 | q4_0 | draft-mtp n-max 2 | temp 1.0 top_p 0.95 top_k 64 | off | 99 layers |

## November 2026 results (older harness, not comparable)

Measured on 2026-11-28/29 on the same GPU. Raw files of these runs are not part of this change.

| configuration | date | unit score | patrol recall | needle | VRAM MiB | gen tok/s |
|---|---|---|---|---|---|---|
| Qwen3.5-4B MTP file, spec off | 2026-11-28 | 0.958 (n=48) | 1.00 (2 runs, 1 false positive) | 1.00 | 3205 | 9.2 @30.6k |
| Qwen3.5-4B MTP file, draft-mtp (live preset) | 2026-11-28 | - | - | - | 3569 | 7.2 @30.6k |
| Qwen3.5-4B, EN, thinking | 2026-11-29 | 0.938 (n=32) | 0.75 (4) | - | - | - |
| Qwen3.5-4B, PT, thinking | 2026-11-29 | 0.906 (n=32) | 0.50 (4) | - | - | - |
| Qwen3.5-4B, PT, no thinking | 2026-11-29 | 0.938 (n=32) | 0.25 (4) | - | - | - |
| S5-nano | 2026-11-28 | 0.812 (n=48) | 0.00 (2) | 1.00 | 3149 | 10.1 @30.6k |
| S5-nano, EN, thinking | 2026-11-29 | 0.844 (n=32) | 0.75 (4, 1 false positive) | - | - | - |
| S5-nano, PT, thinking | 2026-11-29 | 0.812 (n=32) | 0.00 (4) | - | - | - |
| S5-nano, PT, no thinking | 2026-11-29 | 0.812 (n=32) | 0.00 (4) | - | - | - |
| Granite 4.2 3B Q4_K_M, KV q8_0 24k | 2026-11-28 | 0.854 (n=48) | 0.00 (2) | 1.00 | 2053 | 11.2 @22k |
| Ternary-Bonsai-2-9B Q2_0 | 2026-11-28 | 0.938 (n=48) | 0.00 (2) | 1.00 | 2811 | 10.0 @30.6k |

## Duplicates and broken presets (observed, nothing changed)

- The three production files have a second directory entry (hard link) and a copy on scratch storage with the same hash.
- Huihui abliterated, Qwen2.5-Coder abliterated and Qwen2.5-0.5B exist both in the server directory and on scratch storage with identical hashes.
- Presets `gemma4:E2B-Q4KM`, `llama3.2:3B`, `qwen3.5:2B`, `smollm2-1.7b` point to symbolic links whose target is outside the server container, so the server cannot open them.

## Considered, not tested

Nanbeige4.3-3B, MiniCPM5-2B, Agents-A1-4B, Nemotron 3.5 Bolt, Dory2.0-4B, Ling-3.0-tiny, VibeThinker-3B, FrogNano-4B, Qwen3.8-4B-Distill, Ministral 3 3B, GAIA 4B, Sabiá-7B, Sabiá-4 (no open weights found).
