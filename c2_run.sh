#!/bin/bash
# PCM-C2 JUWEL-zip: the one command that reproduces every number.   [$RUNNER] bash c2_run.sh   (set DATA_ROOT; $RUNNER is an optional run-slot wrapper)
# The whole run holds ONE machine-wide run slot ($RUNNER, optional; nice 20) and runs one heavy process at a time,
# each under pgate.sh (paused while memory pressure >= 2), MLX CPU only. Verifies the frozen prereg, code, corpus and
# checkpoint shas; then: 2 KB smoke round trip, baselines, per file JUWEL-zip compress + decompress + byte comparison,
# reference light eval, aggregate -> RESULTS-C2.json + RESULTS-C2.tables.md.
set -euo pipefail
cd "$(dirname "$0")"
PY=python3
export PYTHONDONTWRITEBYTECODE=1
FILES="prose code technical"
shasum -a 256 -c PREREG-PCM-C2.json.sha256
shasum -a 256 -c SHA256SUMS-inputs-r2
mkdir -p out raw logs smoke
gate() { bash pgate.sh "logs/pgate-$1.tsv" "${@:2}"; }

# 1. smoke: 2 KB round trip
gate smoke "$PY" juwelzip.py compress smoke/smoke2k.bin smoke/smoke2k.jz --stats smoke/compress.json
gate smoke "$PY" juwelzip.py decompress smoke/smoke2k.jz smoke/smoke2k.out --stats smoke/decompress.json
cmp smoke/smoke2k.bin smoke/smoke2k.out && echo "smoke round trip OK"
if [ -e smoke/smoke2k-run0.jz ]; then  # pre-freeze compression of the same file in another process
  cmp -s smoke/smoke2k.jz smoke/smoke2k-run0.jz && echo "smoke .jz identical across runs" || echo "smoke .jz DIFFERS across runs"
fi

# 2. baselines
gate baselines "$PY" c2_baselines.py

# 3. JUWEL-zip, sequential: compress then decompress each file, then compare bytes
for f in $FILES; do
  gate "c-$f" "$PY" juwelzip.py compress "corpus/$f.bin" "out/$f.jz" --stats "raw/jz_${f}_compress.json" \
    > "logs/c-$f.out" 2>&1
  gate "d-$f" "$PY" juwelzip.py decompress "out/$f.jz" "out/$f.out" --stats "raw/jz_${f}_decompress.json" \
    > "logs/d-$f.out" 2>&1
  cmp "corpus/$f.bin" "out/$f.out" && echo "$f round trip OK"
done

# 4. reference bpb (light eval of the served checkpoint + eval protocol on the corpus) and aggregate
gate lighteval "$PY" c2_lighteval.py > logs/lighteval.out 2> logs/lighteval.err
"$PY" c2_aggregate.py
