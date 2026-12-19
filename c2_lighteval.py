"""PCM-C2 reference bpb for the gap analysis (teacher-forced, batched full forward; NOT the compressor's code path).
  (a) the P0 light dev eval of the served checkpoint d5ef086a: 5 streams, dev windows [0, 7] of 8, rows of 512
      ids, passes 4, fixed s0 (logic of c1_eval.py / train.py:121-139, read from the frozen P0 release code);
  (b) the same protocol on the 3 C2 corpus files: each file cut into consecutive 512-byte rows (last row shorter),
      each row read from model position 0, the first byte of each row not predicted (as in the trainer).
usage: nice -n 19 PY c2_lighteval.py   -> raw/lighteval.json
"""
import json, math, os, sys, time
from pathlib import Path
import numpy as np

C2 = Path(__file__).resolve().parent
sys.path.insert(0, str(C2))
import juwelzip as JZ  # noqa: E402  (checkpoint path, sha check, frozen code path, MLX CPU setup)

model = JZ.load_model()
import mlx.core as mx  # noqa: E402
import data as DT  # noqa: E402  (frozen one/trainer/data.py)

SEQ, PASSES, BATCH = 512, 4, 16
DATA = Path(os.environ["DATA_ROOT"])
STREAMS = ("stream_1", "stream_2", "stream_3", "stream_4", "stream_5")  # identifiers generalised; see EDITED-AFTER-PUBLICATION.md


def text_dev_rows(st, seq, slices, n_ids, index):
    """train.py:121-139 dev windows (verbatim logic, as in C1/c1_lib.py)."""
    L = len(st.ids)
    k, n = slices, min(n_ids, L) // seq * seq
    offs = [(i * (L - n) // max(k - 1, 1)) // seq * seq for i in range(k)]
    offs = [offs[i] for i in index]
    ids = np.concatenate([np.asarray(st.ids[o:o + n], dtype=np.int32) for o in offs])
    src = np.concatenate([np.asarray(st.src[o:o + n], dtype=np.int32) for o in offs])
    return ids.reshape(-1, seq), src.reshape(-1, seq)


def nll_rows(X, S, W):
    o = model(mx.array(X), mx.array(S), passes=PASSES)
    lp = o["logits"].astype(mx.float32)
    nll = -mx.take_along_axis(lp[:, :-1], mx.array(X[:, 1:])[..., None], axis=-1)[..., 0]
    w = mx.array(W[:, 1:])
    a, b = mx.sum(mx.where(w > 0, nll, 0.0) * w), mx.sum(w)
    mx.eval(a, b)
    return float(a.item()), float(b.item())


out = {"ckpt_sha256": JZ.CKPT_SHA, "passes": PASSES, "seq": SEQ, "device": str(mx.default_device()),
       "light_eval": {}, "corpus_eval_protocol": {}}
t0 = time.perf_counter()
table = DT.weight_table(False)
for n in STREAMS:
    sp = "valid" if (DATA / f"{n}.valid.ids.npy").exists() else "dev"
    st = DT.open_stream(DATA, n, sp, 2048)
    x, s = text_dev_rows(st, SEQ, 8, 16384, [0, 7])
    tot = cnt = 0.0
    for i in range(0, len(x), BATCH):
        a, b = nll_rows(x[i:i + BATCH], s[i:i + BATCH], DT.target_weights(x[i:i + BATCH], s[i:i + BATCH], table))
        tot, cnt = tot + a, cnt + b
    out["light_eval"][n] = {"split": sp, "rows": int(len(x)), "targets": cnt, "bpb": tot / cnt / math.log(2)}
    print(n, round(out["light_eval"][n]["bpb"], 4), round(time.perf_counter() - t0), file=sys.stderr, flush=True)
out["light_eval_macro_bpb"] = float(np.mean([v["bpb"] for v in out["light_eval"].values()]))
for f in ("prose", "code", "technical"):
    b = np.frombuffer((C2 / f"corpus/{f}.bin").read_bytes(), np.uint8).astype(np.int32)
    nf = len(b) // SEQ * SEQ
    tot = cnt = 0.0
    full = b[:nf].reshape(-1, SEQ)
    for i in range(0, len(full), BATCH):
        X = full[i:i + BATCH]
        a, c = nll_rows(X, np.zeros_like(X), np.ones(X.shape, np.float32))
        tot, cnt = tot + a, cnt + c
    if len(b) > nf + 1:
        X = b[nf:][None]
        a, c = nll_rows(X, np.zeros_like(X), np.ones(X.shape, np.float32))
        tot, cnt = tot + a, cnt + c
    out["corpus_eval_protocol"][f] = {"bytes": int(len(b)), "targets": cnt, "bpb": tot / cnt / math.log(2)}
    print(f, round(out["corpus_eval_protocol"][f]["bpb"], 4), file=sys.stderr, flush=True)
out["eval_s"] = time.perf_counter() - t0
(C2 / "raw/lighteval.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps({"light": {k: round(v["bpb"], 4) for k, v in out["light_eval"].items()},
                  "corpus": {k: round(v["bpb"], 4) for k, v in out["corpus_eval_protocol"].items()}}))
