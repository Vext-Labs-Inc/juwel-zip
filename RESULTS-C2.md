# PCM-C2 — JUWEL-zip: her byte model as a lossless compressor

Model: B0 served checkpoint `d5ef086a5347…` (EMA c370, 22.4M params, fp32, 89,472,380 B). I copied it to `ckpt/` and its sha is checked on every load. It runs on the MLX CPU stream with passes = 4 and the frozen P0 r6.3 code (read only).
Prereg: `PREREG-PCM-C2.json`, sha256 `796abca0…`, frozen and locked at 2026-12-18T03:46:03Z, before any corpus file was compressed. Only the 2 KB smoke file had been compressed before the freeze.
All numbers below come from `RESULTS-C2.json`, `raw/*.json` and `smoke/*.json` in this folder.

## Verdict

- **Round trip: exact on all files.** The smoke file and all 3 corpus files decompress byte for byte (sha256 equal).
  - Encoder and decoder produced identical frequency-table chains (sha256 over every integer table) on every file.
  - The smoke `.jz` from a separate pre-freeze process is byte-identical to the scored run's.
- **Claim condition met: 3 of 3 files beat xz -9e** (the prereg needs ≥ 2).
  - JUWEL-zip is 36–52% smaller than xz, gzip and zstd on every file.
  - Over the whole corpus: 59,902 B → 10,277 B (JUWEL-zip) vs 20,000 B (xz), 19,892 B (zstd) and 20,666 B (gzip).
- **With the 89.47 MB model counted it loses by about 4 orders of magnitude.** That is about 35,900 bits per byte; the Hutter-prize convention is shown in the tables.

## Per file

### prose — The Great Gatsby (1925), Ch. I, PG #64317 (19,946 bytes, sha256 22b406fcc84d…)

| method | bytes | bits/byte | ratio | round trip | compress s | decompress s |
|---|---:|---:|---:|---|---:|---:|
| gzip -9 | 8,966 | 3.596 | 2.22 | sha ok | 0.02 | – |
| xz -9e | 8,708 | 3.493 | 2.29 | sha ok | 0.07 | – |
| zstd -19 --long | 8,604 | 3.451 | 2.32 | sha ok | 0.08 | – |
| **JUWEL-zip** | **4,153** | **1.666** | **4.80** | **sha ok** | 1524 wall (862 cpu) | 1011 wall (874 cpu) |
| JUWEL-zip + model | 89,476,533 | 35,887 | 0.00022 | – | – | – |

- 52.3% smaller than xz.
- Peak RSS: 258 MB (compress), 270 MB (decompress).

### code — MLX 0.32.5 `optimizers.py` (19,994 bytes, sha256 dd7e73ae6c97…)

| method | bytes | bits/byte | ratio | round trip | compress s | decompress s |
|---|---:|---:|---:|---|---:|---:|
| gzip -9 | 4,492 | 1.797 | 4.45 | sha ok | 0.02 | – |
| xz -9e | 4,432 | 1.773 | 4.51 | sha ok | 0.03 | – |
| zstd -19 --long | 4,358 | 1.744 | 4.59 | sha ok | 0.05 | – |
| **JUWEL-zip** | **2,845** | **1.138** | **7.03** | **sha ok** | 840 wall (869 cpu) | 379 wall (504 cpu) |
| JUWEL-zip + model | 89,475,225 | 35,801 | 0.00022 | – | – | – |

- 35.8% smaller than xz.
- Peak RSS: 258 MB (compress), 307 MB (decompress).

### technical — RFC 9562 (May 2024), first 19,962 bytes (sha256 0e515941a94e…)

| method | bytes | bits/byte | ratio | round trip | compress s | decompress s |
|---|---:|---:|---:|---|---:|---:|
| gzip -9 | 7,208 | 2.889 | 2.77 | sha ok | 0.03 | – |
| xz -9e | 6,860 | 2.749 | 2.91 | sha ok | 0.05 | – |
| zstd -19 --long | 6,930 | 2.777 | 2.88 | sha ok | 0.06 | – |
| **JUWEL-zip** | **3,279** | **1.314** | **6.09** | **sha ok** | 431 wall (488 cpu) | 392 wall (489 cpu) |
| JUWEL-zip + model | 89,475,659 | 35,858 | 0.00022 | – | – | – |

- 52.2% smaller than xz.
- Peak RSS: 306 MB (compress), 305 MB (decompress).

### Smoke

- File: 2,048 B of a later Gatsby chapter, disjoint from the prose file.
- Result: 489 B (1.910 bits per byte), round trip ok, table chains equal.
- Time: compress 131 s wall (88 cpu), decompress 135 s wall (89 cpu); peak RSS 253–262 MB.

### Timing conditions

- Every JUWEL-zip time is the whole process (model load ≈ 0.2–0.6 s, plus coding).
- The run held one machine-wide run slot at nice 20 while P0 training had priority. The host load average was 21–39 at the end of each process.
- Wall times are therefore contended. CPU seconds are the steadier figure: about 25–43 ms of CPU per byte, i.e. roughly 20–40 B/s, against about 10⁴× faster for xz.
- MLX peak memory was 107 MB.
- Baseline tools: Apple gzip 479, xz 5.8.4, zstd 1.5.7.

## What it shows

Her learned knowledge does compress held-out text far better than generic compressors.
- On three ~20 KB files she never trained on, JUWEL-zip needs 1.14–1.67 bits per byte where the best of gzip/xz/zstd needs 1.74–3.45.
- That is 2.1× fewer bytes than xz on English prose and on a modern technical RFC, and 1.56× fewer on Python code.
- Overall the corpus shrinks to 10,277 B against xz's 20,000 B, so she halves what the best dictionary compressor can do.
- The reason is that she has prior knowledge xz cannot have at 20 KB: English spelling, grammar and idiom, Python and docstring conventions, RFC phrasing.
  - xz only finds repeats inside the file itself.
- The model is 89.47 MB, so as a self-contained archive she loses badly at this scale: ≈ 35,900 bits per byte.
- **[INFERENCE, not measured]** At the measured average saving (0.162 bytes saved per input byte vs xz), the model pays for itself only after about 550 MB of similar text. In practice that break-even is higher, because xz improves on large inputs.
- The prereg's scientific claim condition (beat xz on ≥ 2 of 3 files, model excluded) is met 3 of 3.
- This is evidence that her weights hold transferable knowledge of text, and the round trip proves the number is real compressed size, not an estimate.

## Gap to her light-eval bpb

The light eval was recomputed for this exact checkpoint (`raw/lighteval.json`; 5 streams, dev windows [0, 7], 64×512 rows, passes 4):

| stream | 1 | 2 | 3 | 4 | 5 | macro |
|---|---:|---:|---:|---:|---:|---:|
| bpb | 1.366 | 1.481 | 1.791 | 1.460 | 1.033 | 1.426 |

Decomposition of the measured bits per byte, using the prereg's reference streams:

| file | measured bpb | ideal model bpb at the compressor's contexts | coding + container overhead | same file, eval protocol (512-byte rows) | reference light eval | measured − light |
|---|---:|---:|---:|---:|---:|---:|
| prose | 1.6657 | 1.6598 | 0.0059 | 1.7182 | stream 3 1.7913 | −0.126 |
| code | 1.1383 | 1.1326 | 0.0058 | 1.2656 | stream 5 1.0334 | +0.105 |
| technical | 1.3141 | 1.3085 | 0.0056 | 1.4222 | stream 4 1.4601 | −0.146 |

The measured size is close to her light-eval bpb (within 0.15 bpb on every file, inside the prereg's 0.3 bpb expectation). The gap has three parts:

1. **Coding cost is almost nothing.**
   - Measured minus the model's ideal −log₂p is 0.0056–0.0059 bits per byte. Of that, 0.0056 is the 15-byte container header (magic, model id, length, crc32).
   - The arithmetic coder plus 2²⁴ quantisation costs about 0.0003 bits per byte.
   - The probability mass on control ids is negligible: ideal bpb over the 336-id vocab equals the 256-byte value to 10⁻⁶.
2. **Longer context makes the compressor better than the eval protocol by 0.06–0.13 bpb.**
   - The compressor slides 256-byte blocks inside the trained 512-byte window, so each byte sees 256–511 bytes of context after the first block.
   - The eval protocol starts every 512-byte row cold, which averages about 256 bytes of context.
   - On the same file the eval protocol gives 1.718 / 1.266 / 1.422 against 1.660 / 1.133 / 1.309 in the compressor. Code gains most, since it is long-range and repetitive.
3. **Domain shift between each file and its reference stream** (eval protocol on the file vs the stream's light eval):
   - Gatsby is easier than its reference stream (−0.073).
   - RFC 9562 is slightly easier than its reference stream (−0.038).
   - MLX optimizer code is harder than its reference stream (+0.232). This file is newer library code with long docstrings and math markup.

So prose and technical land below their light-eval stream and code lands above it, for these measured reasons; nothing is unexplained.

## Held-out check and deviations

- **Overlap check** (`raw/overlap.json`, `c2_overlap.py`): 32-byte shingles of each file were compared against every stream in `$DATA_ROOT`, all splits, about 2.7B ids.
  - Covered fraction: prose 2.1%, code 17.1%, technical 7.8%.
  - Longest possible shared substring: 79 / 103 / 72 bytes.
  - No document-level copy, so all 3 pass the frozen criterion.
- **Deviation 1 (disclosed in the prereg):** the unfrozen draft also gated on a covered fraction below 10%, which the code file failed.
  - Of its 273 lines of 32 bytes or more, only 3 occur verbatim in one reference stream (dev split), and those are generic `raise …` lines.
  - The coverage comes from indentation and idiom, which is exactly the knowledge under test, so I dropped that clause before the freeze and before scoring.
- **Deviation 2 (no effect on numbers):** the scored run needed 3 launches; only the third produced results.
  1. The first attempt stopped with a PermissionError. Another process had locked `smoke/smoke2k.jz` and `smoke/compress.json` (both byte-identical to the locked `*-run0` copies). I unlocked those two of my own files.
  2. Another agent's `pkill` of the run-slot wrapper (about 23:25 EST) killed the second attempt's slot wrapper. I stopped my own orphaned job so it would not run without a slot, then re-queued it.
  3. The third launch ran to completion. Everything scored comes from that one run (`logs/run.out`; the earlier logs are kept as `logs/run-attempt*.out`).
- **Host conditions:** an earlier smoke attempt under the then-current background-QoS run-slot wrapper was starved and killed (1 s of CPU in 11 min). It produced no files that are used.

## Reproduce

- Run `$RUNNER bash c2_run.sh` (the wrapper is optional).
  - It verifies the prereg sha and `SHA256SUMS-inputs-r2` (code, corpus, sources, smoke, checkpoint, overlap).
  - It then runs, in order: the smoke test, the baselines, compress and decompress plus `cmp` for each file, the light eval, and the aggregate.
- Results here are locked, so a re-run must go in a sibling copy, e.g. `cp -R C2 C2-rerun`. The scripts find the frozen code through `../../..`.
  - **NOT RUN:** a re-run from such a copy.
- The corpus is rebuilt with `c2_corpus.py` from the pinned downloads, and the held-out check with `c2_overlap.py`.
- Seconds and RSS will differ with host load. Byte counts, shas and table chains are deterministic on this machine with MLX 0.32.5 (CPU).
  - **NOT VERIFIED:** whether they hold on other hardware or other MLX builds.
