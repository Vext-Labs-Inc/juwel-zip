# JUWEL-zip

A lossless file compressor whose probability model is **JUWEL One**, a 22.4M-parameter byte-level neural model from Vext Labs.

JUWEL-zip is an arithmetic coder driven by the model's next-byte predictions. Encoder and decoder run the identical prediction path, so every file round-trips **exactly**: verified byte for byte and with a sha256 chain over every probability table on both sides.

## Results (preregistered, independently reviewed)

The prereg was frozen at 2026-12-18T03:46:03Z, before any corpus file was compressed (`PREREG-PCM-C2.json`, sha256 `796abca0…` as frozen; the published file was edited afterwards, see `EDITED-AFTER-PUBLICATION.md` for its current sha256). Its claim condition was that JUWEL-zip beats `xz -9e` on at least 2 of 3 files. **It beat xz on 3 of 3.**

| file | source | original bytes | gzip -9 | xz -9e | zstd -19 --long | JUWEL-zip | JUWEL-zip bits/byte | smaller than xz |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| prose | pg64317.txt | 19,946 | 8,966 | 8,708 | 8,604 | **4,153** | 1.666 | 52.3% |
| code | mlx-0.32.5-optimizers.py | 19,994 | 4,492 | 4,432 | 4,358 | **2,845** | 1.138 | 35.8% |
| technical | rfc9562.txt | 19,962 | 7,208 | 6,860 | 6,930 | **3,279** | 1.314 | 52.2% |
| **total** | | 59,902 | 20,666 | 20,000 | 19,892 | **10,277** | 1.373 | 48.6% |

- Round trip: exact on every file (sha256 equal; identical frequency-table chains on encode and decode).
- A second model's review reproduced the gzip, xz and JUWEL-zip sizes exactly; zstd differed by 1 byte (`REVIEW-C2-sonnet.md`, `RESULTS-C2-ADDENDUM-1.md`).

## What this does **not** show

- **The model is not counted above.** JUWEL One weighs 89.47 MB (fp32). With the model counted, JUWEL-zip loses to every baseline by about four orders of magnitude (≈ 35,900 bits per byte on these ~20 KB files). The result is about how well the model predicts bytes, not a practical archiver.
- **It is slow:** about 20–40 bytes/s (25–43 ms of CPU per byte, one model step per byte), roughly 10⁴× slower than xz.
- **Three ~20 KB files are a small corpus.** Contamination was checked: none of the three texts appears in the model's training data (`c2_overlap.py`).
- Decoding must run on the same platform and MLX build as encoding (float determinism).

## Contents

| File | What it is |
|---|---|
| `juwelzip.py` | The codec: `compress` / `decompress`, binary arithmetic coder (48-bit state), container format `JZ` v1 |
| `c2_corpus.py` | Rebuilds the exact test corpus from public sources (URLs and sha256s in `corpus/CORPUS.json`) |
| `c2_baselines.py`, `c2_aggregate.py`, `c2_overlap.py`, `c2_lighteval.py`, `c2_run.sh`, `pgate.sh` | Baselines, aggregation, the training-overlap check, a reference eval, and the one-command run script |
| `PREREG-PCM-C2.json`, `PREREG-FROZEN-AT.txt` | The frozen preregistration |
| `RESULTS-C2.md`, `RESULTS-C2.json`, `RESULTS-C2.tables.md`, `RESULTS-C2-ADDENDUM-1.md` | Results and the post-review addendum |
| `REVIEW-C2-sonnet.md` | The independent second-model review |
| `SHA256SUMS-*` | Checksums from the original run (`SHA256SUMS-inputs-r2` and `SHA256SUMS-C2-r2` re-seal the files edited after publication) |
| `EDITED-AFTER-PUBLICATION.md` | What was changed after publication, when and why |

**Not included in this release:** the JUWEL One model code and weights. `juwelzip.py` loads them from paths in the original research tree, so the code documents the method but will not run until they are published. The test texts are not redistributed; `c2_corpus.py` downloads and verifies them.

## Corpus sources

- **prose:** F. Scott Fitzgerald, *The Great Gatsby* (1925), Chapter I, Project Gutenberg #64317 (public domain in the US).
- **code:** `mlx/optimizers/optimizers.py` from MLX v0.32.5 (MIT license, Apple).
- **technical:** RFC 9562 (IETF).

## License

Apache-2.0 for the code in this repository. Third-party texts keep their own terms and are not included.
