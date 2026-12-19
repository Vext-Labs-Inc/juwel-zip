# Edited after publication

| | |
|---|---|
| Edited | 2026-12-19T19:15Z, after the first publication of this repository |
| Why | At the owner's request: the original files named the sources of the model's training data and several internal paths. They are removed from the current files |
| Earlier version | This repository is being re-published with a fresh history, so the earlier version is no longer public. **The original repository history is preserved privately and is available for verification on request** |
| Original freeze | The preregistration was frozen at **2026-12-18T03:46:03Z** (`PREREG-FROZEN-AT.txt`). Its sha256 as frozen was **796abca04419b4b2ee6ab2cf36c9eb7a82df764abb5369b8b5e7eeeed81ccb3d** |
| Current prereg sha256 | **cadcb05b8e3d199eaf9b7e009cb29b8413abf9ffb6a13804e0b4f979f327460a** (`PREREG-PCM-C2.json`, also in `PREREG-PCM-C2.json.sha256`) |
| Seals | The original sum files `SHA256SUMS-C2`, `SHA256SUMS-C2-ADDENDUM-1` and `SHA256SUMS-inputs` are kept unchanged and still record the original hashes; they no longer match the edited files (`SHA256SUMS-inputs` fails on `c2_corpus.py`, `c2_overlap.py`, `c2_lighteval.py`, `c2_run.sh`, `pgate.sh` and `corpus/CORPUS.json`). `SHA256SUMS-inputs-r2` holds the current hashes of the edited inputs, and `c2_run.sh` now checks that file instead of `SHA256SUMS-inputs`. `SHA256SUMS-C2-r2` re-seals the rest of the sealed set |
| The edit is not a change of results | **Every measured number is unchanged**: sizes, bits per byte, baselines, overlap bounds, the pass/fail criteria and the claim. Only identifiers, descriptions and paths were changed |

## What was removed or generalised, by category

1. The names of the training-data sources and of the datasets the reference streams come from. The five reference streams are now called `stream_1` … `stream_5` (in their original order), and in the prose "stream 1" … "stream 5".
2. The list of streams and the names of the data manifests that the overlap check scanned. It now says "every stream, all splits".
3. Descriptions of what two of the reference streams contain, and the dataset snapshots used to date the test files.
4. The reviewer's per-stream scan scope, reworded without stream names.
5. A path to an internal runtime in `c2_run.sh` (now `python3`).
6. Internal paths and tool names: the run-slot wrapper (now an optional `$RUNNER`), the data directory (now `$DATA_ROOT`, read from the environment by `c2_lighteval.py` and `c2_overlap.py`), the trainer config path (now `$MODEL_CONFIG`) and the stop-file in `pgate.sh` (now an optional `$STOP_FILE`).

## Files changed

`PREREG-PCM-C2.json`, `RESULTS-C2.md`, `RESULTS-C2.json`, `RESULTS-C2.tables.md`, `RESULTS-C2-ADDENDUM-1.md`, `REVIEW-C2-sonnet.md`, `corpus/CORPUS.json`, `c2_corpus.py`, `c2_lighteval.py`, `c2_overlap.py`, `c2_run.sh`, `pgate.sh`, `README.md`, `PREREG-PCM-C2.json.sha256`. New: this note, `SHA256SUMS-inputs-r2`, `SHA256SUMS-C2-r2`.

`RESULTS-C2.json` and `RESULTS-C2.md` keep the original `prereg_sha256` / "sha256 `796abca0…`" text on purpose: it is the hash of the frozen file. The scripts that read the data directory cannot run from this repository anyway (the model and data are not published), so the renames change no result.
