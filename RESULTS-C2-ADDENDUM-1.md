# PCM-C2 — Addendum 1 (after review `REVIEW-C2-sonnet.md`: PASS)

`RESULTS-C2.md` is locked and is not edited. It is sha256 `a852bdbec304…` in `SHA256SUMS-C2`. This addendum adds three points requested from the review. It changes no measured number.

## 1. Speed belongs in the Verdict

Add this line to the Verdict:

- **Speed: about 20–40 B/s, roughly 10⁴× slower than xz.**
  - JUWEL-zip used 25–43 ms of CPU per byte.
  - On the same ~20 KB files, xz -9e took 0.03–0.07 s.
  - Compress and decompress cost the same, because both run one model step per byte.

## 2. The review measured zstd 1 byte larger

| file | zstd in RESULTS-C2 | zstd in the review |
|---|---:|---:|
| prose | 8,604 | 8,605 |
| code | 4,358 | 4,359 |
| technical | 6,930 | 6,931 |

- The scored run used `zstd -19 --long -q -c`, zstd v1.5.7 (`raw/baselines.json`).
- The 1-byte difference is probably a zstd version or frame-header (flag) difference. It is NOT VERIFIED which.
- It does not affect the claim. The claim is judged against xz, and JUWEL-zip is also 34.7–52.7% smaller than zstd on every file with either figure.
- gzip, xz and the JUWEL-zip sizes matched the review exactly.

## 3. Max overlap is only partly confirmed independently

- RESULTS-C2 reports upper bounds on the longest substring shared with any P0 stream: prose 79, code 103, technical 72 bytes.
  - Source: `c2_overlap.py`, 32-byte shingle runs over all `$DATA_ROOT` streams.
- The review used an independent method: 8-byte key, 24-byte seed, then exact extension.
  - It scanned only the dev and train splits of one stream and the dev split of another.
  - Its longest verbatim matches there were prose 74, code 54, technical 65 bytes, all within the claimed bounds.
- The review did not scan the train split of the second stream or any of the other streams.
  - So the code file's 103-byte bound, which likely comes from the train split of the second stream, is NOT independently confirmed.
  - Nothing the review saw contradicts it.
- "Held-out" here means no verbatim copy of the document. It does not exclude near-duplicate or derivative content: the code file's 32-byte coverage is 17.1%, as RESULTS-C2 states.
