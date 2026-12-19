"""PCM-C2 baselines: gzip -9 -n, xz -9e, zstd -19 --long on each corpus file; round trip checked by sha256.
usage: python c2_baselines.py [file ...]   (default: prose code technical) -> raw/baselines.json
"""
import hashlib, json, os, subprocess, sys, time
from pathlib import Path

C2 = Path(__file__).resolve().parent
TOOLS = {
    "gzip": (["gzip", "-9", "-n", "-c"], ["gzip", "-d", "-c"], ".gz"),
    "xz": (["xz", "-9e", "-c"], ["xz", "-d", "-c"], ".xz"),
    "zstd": (["zstd", "-19", "--long", "-q", "-c"], ["zstd", "-d", "--long", "-q", "-c"], ".zst"),
}


def version(tool):
    r = subprocess.run([tool, "--version"], capture_output=True, text=True)
    return (r.stdout or r.stderr).splitlines()[0].strip()


def run(cmd, data):
    t = time.perf_counter()
    r = subprocess.run(["nice", "-n", "19", *cmd], input=data, capture_output=True, check=True)
    return r.stdout, time.perf_counter() - t


def main():
    files = sys.argv[1:] or ["prose", "code", "technical"]
    res = {"versions": {t: version(t) for t in TOOLS}, "files": {}}
    for f in files:
        src = C2 / (f if "/" in f else f"corpus/{f}.bin")
        data = src.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        row = {"orig_bytes": len(data), "orig_sha256": sha}
        for t, (c, d, ext) in TOOLS.items():
            comp, tc = run(c, data)
            back, td = run(d, comp)
            (C2 / "out" / (src.stem + ext)).write_bytes(comp)
            row[t] = {"bytes": len(comp), "bits_per_byte": 8 * len(comp) / len(data), "compress_s": tc,
                      "decompress_s": td, "roundtrip_ok": hashlib.sha256(back).hexdigest() == sha}
        res["files"][src.stem] = row
    res["loadavg_end"] = os.getloadavg()
    (C2 / "raw/baselines.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({f: {t: r[t]["bytes"] for t in TOOLS} for f, r in res["files"].items()}))


if __name__ == "__main__":
    main()
