"""PCM-C2 held-out check: verbatim overlap of each corpus file with EVERY id stream in $DATA_ROOT (all splits).
Every K-byte substring (shingle) of a corpus file is hashed with a fixed random 64-bit linear hash; each stream is scanned
in chunks with the same hash (numpy, uint64 wraparound); hash hits are confirmed by exact comparison of the K ids.
Reports per file: shingles confirmed present anywhere in P0, the fraction of file bytes they cover, and the longest run of
consecutive present shingles (a verbatim match of >= run + K - 1 bytes is NOT implied, only possible; it is an upper
bound on the longest shared substring). Read-only against $DATA_ROOT. usage: nice -n 19 python c2_overlap.py
"""
import json, os, sys, time, hashlib
from pathlib import Path
import numpy as np

C2 = Path(__file__).resolve().parent
P0 = Path(os.environ["DATA_ROOT"])
K = 32
CHUNK = 1 << 24
FILES = ("prose", "code", "technical")
W = np.random.default_rng(20261217).integers(1, 2**63, size=K, dtype=np.uint64) | np.uint64(1)


def hashes(a):
    """a: 1-D array of ids (any int dtype). Returns uint64 hash of every K-window: h[i] = sum_j a[i+j] * W[j] (mod 2^64)."""
    a = a.astype(np.uint64)
    n = len(a) - K + 1
    if n <= 0:
        return np.zeros(0, np.uint64)
    h = np.zeros(n, np.uint64)
    with np.errstate(over="ignore"):
        for j in range(K):
            h += a[j:j + n] * W[j]
    return h


def main():
    t0 = time.time()
    corp = {f: np.frombuffer((C2 / f"corpus/{f}.bin").read_bytes(), np.uint8) for f in FILES}
    ch = {f: hashes(a) for f, a in corp.items()}
    present = {f: np.zeros(len(h), bool) for f, h in ch.items()}
    occ = {}  # hash -> corpus shingles [(file, position)]
    for f in FILES:
        for p, hv in enumerate(ch[f].tolist()):
            occ.setdefault(hv, []).append((f, p))
    left = {hv: len(v) for hv, v in occ.items()}  # unconfirmed shingles per hash
    remaining = np.array(sorted(occ), np.uint64)

    def confirm(hv, win):
        """Mark every corpus shingle with hash hv whose bytes equal win. Returns how many were newly marked."""
        new = 0
        for f, p in occ[hv]:
            if not present[f][p] and np.array_equal(corp[f][p:p + K].astype(np.int64), win):
                present[f][p] = True
                left[hv] -= 1
                new += 1
        return new
    streams = sorted(p.name for p in P0.glob("*.ids.npy"))
    scanned = {}
    for s in streams:
        arr = np.load(P0 / s, mmap_mode="r")
        n, hits = len(arr), 0
        for o in range(0, n, CHUNK):
            a = np.asarray(arr[o:min(n, o + CHUNK + K - 1)])
            h = hashes(a)
            idx = np.nonzero(np.isin(h, remaining))[0]
            if len(idx) == 0:
                continue
            changed = False
            order = np.argsort(h[idx], kind="stable")
            hs, ps = h[idx][order], idx[order]
            cuts = np.concatenate([[0], np.flatnonzero(np.diff(hs)) + 1, [len(hs)]])
            for g0, g1 in zip(cuts[:-1], cuts[1:]):
                hv = int(hs[g0])
                for i in ps[g0:g1][:64]:  # a few occurrences suffice; >1 only matters on a hash collision
                    new = confirm(hv, a[i:i + K].astype(np.int64))
                    hits += new
                    changed |= new > 0
                    if left[hv] == 0:
                        break
            if changed:
                remaining = np.array([v for v in remaining.tolist() if left[v] > 0], np.uint64)
        scanned[s] = {"ids": int(n), "new_confirmed_shingles": hits}
        print(s, n, hits, round(time.time() - t0), file=sys.stderr, flush=True)
    res = {"k": K, "hash_seed": 20261217, "streams": scanned, "files": {}}
    for f in FILES:
        pr = present[f]
        cov = np.zeros(len(corp[f]), bool)
        for p in np.nonzero(pr)[0]:
            cov[p:p + K] = True
        run = best = 0
        for v in pr:
            run = run + 1 if v else 0
            best = max(best, run)
        res["files"][f] = {"bytes": int(len(corp[f])), "shingles": int(len(pr)), "shingles_present": int(pr.sum()),
                           "covered_bytes": int(cov.sum()), "covered_frac": float(cov.mean()),
                           "longest_present_run": int(best),
                           "longest_shared_substring_upper_bound_bytes": int(best + K - 1) if best else 0,
                           "sha256": hashlib.sha256(corp[f].tobytes()).hexdigest()}
    res["wall_s"] = round(time.time() - t0, 1)
    (C2 / "raw/overlap.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({f: (v["shingles_present"], round(v["covered_frac"], 4), v["longest_present_run"])
                      for f, v in res["files"].items()}))


if __name__ == "__main__":
    main()
