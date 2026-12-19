"""JUWEL-zip (PCM-C2): a lossless file compressor whose probability model is JUWEL One (frozen B0 served checkpoint).

    python juwelzip.py compress   <in> <out.jz> [--stats s.json]
    python juwelzip.py decompress <in.jz> <out>  [--stats s.json]

Model -> probabilities (identical code path in both directions, `Predictor`):
  * byte t is predicted from a sliding context in blocks of STRIDE=256 bytes inside the trained 512-id window:
    for t in block [k, k+256) the context is bytes [max(0, k-256), t), always starting at model position 0, exactly
    like the trainer's 512-id rows (seq 512, no BOS, src = SRC_TEXT). At each block start a fresh KV-cached Decoder is
    prefilled with the previous 256 bytes in ONE feed call; inside the block every byte is fed one at a time.
    Context length per prediction: 256..511 bytes (block 0: 0..255; byte 0 has no context and is coded uniformly).
  * the final pointer-mixed log-probs over ids 0..255 are renormalised in float64 and quantised to integer
    frequencies summing to TOTAL = 2^24 with a floor of 1 per byte (remainder on the first argmax).
  * passes = 4 (max trained depth), MLX CPU stream, fp32 weights, fixed s0 table (no noise): deterministic.
Encoder and decoder call the same Predictor.freqs() after the same Predictor.push() sequence, so the integer tables
are bit-identical whenever the float forward is (same machine + same MLX build); a running sha256 over every table is
written to the stats on both sides to prove it.
Coder: Nayuki-style binary arithmetic coder, 48-bit state (Python ints).
Container: magic b"JZ" | version 1 | 4 bytes model sha256 prefix | uvarint length | crc32 of original | payload.
"""
import argparse, hashlib, json, math, os, resource, struct, sys, time, zlib
from pathlib import Path

import numpy as np

C2 = Path(__file__).resolve().parent
R4 = C2.parents[2]
ONE = R4 / "research/pcm/B0/frozen/code/one-p0-r6.3/one"  # frozen copy of the P0 release code (read only)
CKPT = C2 / "ckpt/served_d5ef086a5347.safetensors"
CKPT_SHA = "d5ef086a5347067e374264e7e27440fd1a3f7bec8c05101ebf4ef2b0452b06ff"
WINDOW, STRIDE, PASSES = 512, 256, 4
TOTAL_BITS, STATE_BITS = 24, 48
TOTAL = 1 << TOTAL_BITS
MAGIC, VERSION = b"JZ", 1


# ---------------------------------------------------------------- arithmetic coder ---------------------------------
class _Coder:
    def __init__(self):
        self.full = 1 << STATE_BITS
        self.half = self.full >> 1
        self.quarter = self.half >> 1
        self.mask = self.full - 1
        self.low, self.high = 0, self.mask
        assert TOTAL <= self.quarter + 2

    def _update(self, lo, hi):
        rng = self.high - self.low + 1
        self.high = self.low + hi * rng // TOTAL - 1
        self.low = self.low + lo * rng // TOTAL
        while ((self.low ^ self.high) & self.half) == 0:
            self._shift()
            self.low = (self.low << 1) & self.mask
            self.high = ((self.high << 1) & self.mask) | 1
        while (self.low & ~self.high & self.quarter) != 0:
            self._underflow()
            self.low = (self.low << 1) ^ self.half
            self.high = ((self.high ^ self.half) << 1) | self.half | 1


class Encoder(_Coder):
    def __init__(self):
        super().__init__()
        self.pending = 0
        self.out = bytearray()
        self.acc, self.nacc = 0, 0

    def _bit(self, b):
        self.acc = (self.acc << 1) | b
        self.nacc += 1
        if self.nacc == 8:
            self.out.append(self.acc)
            self.acc, self.nacc = 0, 0

    def _shift(self):
        b = self.low >> (STATE_BITS - 1)
        self._bit(b)
        for _ in range(self.pending):
            self._bit(b ^ 1)
        self.pending = 0

    def _underflow(self):
        self.pending += 1

    def encode(self, cum, sym):
        self._update(int(cum[sym]), int(cum[sym + 1]))

    def finish(self):
        self._bit(1)
        if self.nacc:
            self.out.append(self.acc << (8 - self.nacc))
        return bytes(self.out)


class Decoder(_Coder):
    def __init__(self, data):
        super().__init__()
        self.data, self.pos = data, 0
        self.code = 0
        for _ in range(STATE_BITS):
            self.code = (self.code << 1) | self._read()

    def _read(self):
        i = self.pos >> 3
        b = (self.data[i] >> (7 - (self.pos & 7))) & 1 if i < len(self.data) else 0
        self.pos += 1
        return b

    def _shift(self):
        self.code = ((self.code << 1) & self.mask) | self._read()

    def _underflow(self):
        self.code = (self.code & self.half) | ((self.code << 1) & (self.mask >> 1)) | self._read()

    def decode(self, cum):
        rng = self.high - self.low + 1
        value = ((self.code - self.low + 1) * TOTAL - 1) // rng
        sym = int(np.searchsorted(cum, value, side="right")) - 1
        self._update(int(cum[sym]), int(cum[sym + 1]))
        return sym


# ---------------------------------------------------------------- model predictor ----------------------------------
def load_model():
    for p in (str(ONE), str(ONE / "trainer")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import mlx.core as mx
    mx.set_default_device(mx.cpu)
    mx.set_cache_limit(256 * 1024 * 1024)
    h = hashlib.sha256()
    with open(CKPT, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    if h.hexdigest() != CKPT_SHA:
        raise SystemExit("checkpoint sha mismatch: %s" % h.hexdigest())
    from model import io as one_io
    import vocab
    model, meta = one_io.load(str(CKPT))
    mx.eval(model.parameters())
    if model.cfg.vocab_size != vocab.VOCAB or vocab.SRC_TEXT != 0:
        raise SystemExit("unexpected vocab layout")
    return model


def quantize(logp):
    """float32 log-probs over the full vocab -> int64 frequencies [256] summing to TOTAL, each >= 1."""
    lp = np.asarray(logp[:256], dtype=np.float64)
    p = np.exp(lp - lp.max())
    p /= p.sum()
    f = np.floor(p * (TOTAL - 256)).astype(np.int64) + 1
    f[int(np.argmax(f))] += TOTAL - int(f.sum())
    return f


UNIFORM = np.full(256, TOTAL // 256, dtype=np.int64)


class Predictor:
    """Next-byte frequency tables from JUWEL One over a sliding context; see the module docstring."""

    def __init__(self, model):
        import mlx.core as mx
        from model.mlx_one import Decoder as KVDecoder
        self.mx, self.KV, self.model = mx, KVDecoder, model
        self.hist = bytearray()
        self.dec = None
        self.lp = None  # float32 log-probs [V] for the next byte, or None (no context: uniform)
        self.table_sha = hashlib.sha256()
        self.ideal_bits = 0.0  # sum of -log2 p_model(byte) over the 256 bytes (renormalised, before quantisation)
        self.ideal_bits_v = 0.0  # sum of -log2 p_model(byte) over the full 336-id vocab (the eval's bpb definition)
        self.n_model = 0

    def _forward(self, ids):
        mx = self.mx
        x = mx.array(np.asarray(ids, dtype=np.int32)[None])
        out = self.dec.feed(x, mx.zeros(x.shape, dtype=mx.int32))  # src = SRC_TEXT (0) for every byte
        last = out[0, -1]
        mx.eval(last)
        return np.array(last, dtype=np.float32)

    def freqs(self):
        t = len(self.hist)
        if t == 0:
            self.lp = None
            f = UNIFORM
        else:
            k = (t // STRIDE) * STRIDE
            if self.dec is None or t == k or (k == 0 and t == 1):
                self.dec = self.KV(self.model, PASSES)
                self.lp = self._forward(self.hist[max(0, k - (WINDOW - STRIDE)):t])
            else:
                self.lp = self._forward(self.hist[t - 1:t])
            f = quantize(self.lp)
        self.table_sha.update(f.tobytes())
        return f

    def push(self, b):
        if self.lp is not None:
            lp = self.lp.astype(np.float64)
            m = lp[:256].max()
            self.ideal_bits += -(lp[b] - m - math.log(np.exp(lp[:256] - m).sum())) / math.log(2)
            self.ideal_bits_v += -lp[b] / math.log(2)
            self.n_model += 1
        else:
            self.ideal_bits += 8.0
            self.ideal_bits_v += 8.0
        self.hist.append(b)


def _cum(f):
    c = np.zeros(257, dtype=np.int64)
    np.cumsum(f, out=c[1:])
    return c


def _uvarint(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def _read_uvarint(data, i):
    n = shift = 0
    while True:
        b = data[i]
        i += 1
        n |= (b & 0x7F) << shift
        shift += 7
        if not b & 0x80:
            return n, i


def compress(data, model):
    pr, enc = Predictor(model), Encoder()
    for b in data:
        enc.encode(_cum(pr.freqs()), b)
        pr.push(b)
    payload = enc.finish() if data else b""
    head = MAGIC + bytes([VERSION]) + bytes.fromhex(CKPT_SHA[:8]) + _uvarint(len(data)) + \
        struct.pack(">I", zlib.crc32(data))
    return head + payload, pr, len(head)


def decompress(blob, model):
    if blob[:2] != MAGIC or blob[2] != VERSION:
        raise SystemExit("not a JUWEL-zip v1 file")
    if blob[3:7] != bytes.fromhex(CKPT_SHA[:8]):
        raise SystemExit("file was made with another model")
    n, i = _read_uvarint(blob, 7)
    crc = struct.unpack(">I", blob[i:i + 4])[0]
    pr = Predictor(model)
    out = bytearray()
    if n:
        dec = Decoder(blob[i + 4:])
        for _ in range(n):
            b = dec.decode(_cum(pr.freqs()))
            pr.push(b)
            out.append(b)
    if zlib.crc32(out) != crc:
        raise SystemExit("crc mismatch: decoded bytes differ from the original")
    return bytes(out), pr, i + 4


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("mode", choices=("compress", "decompress"))
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--stats")
    a = ap.parse_args()
    t0, c0 = time.perf_counter(), time.process_time()
    model = load_model()
    t_load = time.perf_counter() - t0
    data = Path(a.src).read_bytes()
    t1 = time.perf_counter()
    if a.mode == "compress":
        res, pr, head = compress(data, model)
        orig, comp = data, res
    else:
        res, pr, head = decompress(data, model)
        orig, comp = res, data
    t_code = time.perf_counter() - t1
    Path(a.dst).write_bytes(res)
    import mlx.core as mx
    n = len(orig)
    st = {"mode": a.mode, "src": str(a.src), "dst": str(a.dst), "orig_bytes": n, "comp_bytes": len(comp),
          "header_bytes": head, "payload_bytes": len(comp) - head,
          "bits_per_byte": 8 * len(comp) / n if n else None,
          "ideal_model_bits_per_byte_256": pr.ideal_bits / n if n else None,
          "ideal_model_bits_per_byte_vocab": pr.ideal_bits_v / n if n else None,
          "orig_sha256": hashlib.sha256(orig).hexdigest(), "comp_sha256": hashlib.sha256(comp).hexdigest(),
          "table_chain_sha256": pr.table_sha.hexdigest(), "model_predictions": pr.n_model,
          "window": WINDOW, "stride": STRIDE, "passes": PASSES, "total_bits": TOTAL_BITS, "state_bits": STATE_BITS,
          "ckpt_sha256": CKPT_SHA, "mlx_version": mx.__version__, "device": str(mx.default_device()),
          "load_s": t_load, "code_wall_s": t_code, "wall_s": time.perf_counter() - t0,
          "cpu_s": time.process_time() - c0, "bytes_per_s": n / t_code if t_code else None,
          "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,  # macOS: bytes
          "mlx_peak_memory_bytes": mx.get_peak_memory(), "loadavg_end": os.getloadavg()}
    if a.stats:
        Path(a.stats).write_text(json.dumps(st, indent=1) + "\n")
    print(json.dumps({k: st[k] for k in ("mode", "orig_bytes", "comp_bytes", "bits_per_byte", "wall_s")}))


if __name__ == "__main__":
    main()
