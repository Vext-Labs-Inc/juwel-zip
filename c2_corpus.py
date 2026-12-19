"""PCM-C2 corpus: cut the 3 held-out files (~20 KB each) from the pinned public sources in corpus/src/.
Deterministic: same sources -> same bytes. Writes corpus/<name>.bin and corpus/CORPUS.json. usage: python c2_corpus.py
"""
import hashlib, json
from pathlib import Path

C2 = Path(__file__).resolve().parent
SRC, OUT = C2 / "corpus/src", C2 / "corpus"
CAP = 20000  # bytes; each file is cut at the last newline at or before CAP

SOURCES = {
    "prose": {
        "file": "pg64317.txt",
        "url": "https://www.gutenberg.org/cache/epub/64317/pg64317.txt",
        "what": "F. Scott Fitzgerald, The Great Gatsby (1925), Project Gutenberg eBook #64317 (public domain in the US "
                "since 2021); Chapter I from its first sentence. Overlap with the training data was checked.",
        "prep": "CRLF -> LF; start at the line 'In my younger and more vulnerable years'; cut at the last LF <= CAP",
        "start": b"In my younger and more vulnerable years",
        "crlf": True,
    },
    "code": {
        "file": "mlx-0.32.5-optimizers.py",
        "url": "https://github.com/ml-explore/mlx/blob/v0.32.5/python/mlx/optimizers/optimizers.py",
        "what": "MLX 0.32.5 python/mlx/optimizers/optimizers.py (MIT, Apple; MLX first released Dec 2023), "
                "copied from the installed wheel",
        "prep": "from byte 0; cut at the last LF <= CAP",
        "start": None,
        "crlf": False,
    },
    "technical": {
        "file": "rfc9562.txt",
        "url": "https://www.rfc-editor.org/rfc/rfc9562.txt",
        "what": "RFC 9562, Universally Unique IDentifiers (UUIDs), May 2024 (IETF Trust; freely redistributable); mixed "
                "prose, ASCII tables/diagrams, hex, page headers and form feeds",
        "prep": "raw bytes from byte 0 (UTF-8 BOM kept); cut at the last LF <= CAP",
        "start": None,
        "crlf": False,
    },
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    rec = {"cap_bytes": CAP, "files": {}}
    for name, s in SOURCES.items():
        raw = (SRC / s["file"]).read_bytes()
        b = raw.replace(b"\r\n", b"\n") if s["crlf"] else raw
        if s["start"]:
            b = b[b.index(s["start"]):]
        b = b[: b.rindex(b"\n", 0, CAP) + 1]
        (OUT / f"{name}.bin").write_bytes(b)
        rec["files"][name] = {k: v for k, v in s.items() if k not in ("start", "crlf")} | {
            "source_bytes": len(raw), "source_sha256": sha(raw), "bytes": len(b), "sha256": sha(b),
            "path": f"corpus/{name}.bin"}
    (OUT / "CORPUS.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps({k: (v["bytes"], v["sha256"][:12]) for k, v in rec["files"].items()}))


if __name__ == "__main__":
    main()
