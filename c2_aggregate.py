"""PCM-C2 aggregate: raw/*.json -> RESULTS-C2.json and RESULTS-C2.tables.md (scored by PREREG-PCM-C2.json rules).
usage: python c2_aggregate.py
"""
import hashlib, json
from pathlib import Path

C2 = Path(__file__).resolve().parent
FILES = ("prose", "code", "technical")
pre = json.loads((C2 / "PREREG-PCM-C2.json").read_text())
MODEL_BYTES = pre["model"]["bytes"]
REF = pre["gap_analysis"]["reference_stream"]
base = json.loads((C2 / "raw/baselines.json").read_text())
le = json.loads((C2 / "raw/lighteval.json").read_text())
ov = json.loads((C2 / "raw/overlap.json").read_text())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text())


res = {"prereg_sha256": sha(C2 / "PREREG-PCM-C2.json"), "files": {}}
sm_c, sm_d = load(C2 / "smoke/compress.json"), load(C2 / "smoke/decompress.json")
res["smoke"] = {"bytes": sm_c["orig_bytes"], "jz_bytes": sm_c["comp_bytes"], "bits_per_byte": sm_c["bits_per_byte"],
                "roundtrip_ok": sha(C2 / "smoke/smoke2k.bin") == sha(C2 / "smoke/smoke2k.out") == sm_d["orig_sha256"],
                "table_chain_equal": sm_c["table_chain_sha256"] == sm_d["table_chain_sha256"]}
wins = 0
for f in FILES:
    c, d = load(C2 / f"raw/jz_{f}_compress.json"), load(C2 / f"raw/jz_{f}_decompress.json")
    b = base["files"][f]
    n = b["orig_bytes"]
    orig_sha = sha(C2 / f"corpus/{f}.bin")
    ok = (orig_sha == sha(C2 / f"out/{f}.out") == d["orig_sha256"] == c["orig_sha256"]
          and sha(C2 / f"out/{f}.jz") == c["comp_sha256"] == d["comp_sha256"])
    jz = c["comp_bytes"]
    beats = jz < b["xz"]["bytes"]
    wins += beats
    ref = REF[f]
    res["files"][f] = {
        "orig_bytes": n, "orig_sha256": orig_sha,
        "gzip_bytes": b["gzip"]["bytes"], "xz_bytes": b["xz"]["bytes"], "zstd_bytes": b["zstd"]["bytes"],
        "jz_bytes": jz, "jz_header_bytes": c["header_bytes"],
        "bpb": {"gzip": b["gzip"]["bits_per_byte"], "xz": b["xz"]["bits_per_byte"], "zstd": b["zstd"]["bits_per_byte"],
                "jz": c["bits_per_byte"], "jz_with_model": 8 * (jz + MODEL_BYTES) / n},
        "ratio": {"gzip": n / b["gzip"]["bytes"], "xz": n / b["xz"]["bytes"], "zstd": n / b["zstd"]["bytes"],
                  "jz": n / jz, "jz_with_model": n / (jz + MODEL_BYTES)},
        "jz_vs_xz_bytes_saved_frac": 1 - jz / b["xz"]["bytes"], "jz_beats_xz": beats,
        "roundtrip_ok": ok, "baselines_roundtrip_ok": all(b[t]["roundtrip_ok"] for t in ("gzip", "xz", "zstd")),
        "table_chain_equal": c["table_chain_sha256"] == d["table_chain_sha256"],
        "time": {"compress_wall_s": c["wall_s"], "compress_cpu_s": c["cpu_s"], "decompress_wall_s": d["wall_s"],
                 "decompress_cpu_s": d["cpu_s"], "model_load_s": [c["load_s"], d["load_s"]],
                 "compress_peak_rss_bytes": c["peak_rss_bytes"], "decompress_peak_rss_bytes": d["peak_rss_bytes"],
                 "mlx_peak_memory_bytes": [c["mlx_peak_memory_bytes"], d["mlx_peak_memory_bytes"]],
                 "loadavg_end": [c["loadavg_end"], d["loadavg_end"]],
                 "baseline_compress_s": {t: b[t]["compress_s"] for t in ("gzip", "xz", "zstd")}},
        "gap": {"measured_bpb": c["bits_per_byte"],
                "ideal_model_bpb_vocab": c["ideal_model_bits_per_byte_vocab"],
                "ideal_model_bpb_256": c["ideal_model_bits_per_byte_256"],
                "coding_overhead_bpb": c["bits_per_byte"] - c["ideal_model_bits_per_byte_256"],
                "header_bpb": 8 * c["header_bytes"] / n,
                "eval_protocol_bpb_on_file": le["corpus_eval_protocol"][f]["bpb"],
                "reference_stream": ref, "reference_light_bpb": le["light_eval"][ref]["bpb"],
                "measured_minus_light": c["bits_per_byte"] - le["light_eval"][ref]["bpb"]},
        "overlap": ov["files"][f],
    }
res["light_eval"] = {k: v["bpb"] for k, v in le["light_eval"].items()}
res["light_eval_macro_bpb"] = le["light_eval_macro_bpb"]
res["model_bytes"] = MODEL_BYTES
res["verdict"] = {
    "roundtrip_all_ok": all(r["roundtrip_ok"] for r in res["files"].values()) and res["smoke"]["roundtrip_ok"],
    "jz_beats_xz_files": wins,
    "scientific_claim": wins >= pre["claim"]["min_files_beating_xz"],
    "total": {k: sum(r[k] for r in res["files"].values())
              for k in ("orig_bytes", "gzip_bytes", "xz_bytes", "zstd_bytes", "jz_bytes")},
}
t = res["verdict"]["total"]
t["jz_with_model_bytes"] = t["jz_bytes"] + MODEL_BYTES
(C2 / "RESULTS-C2.json").write_text(json.dumps(res, indent=1) + "\n")

L = []
for f, r in res["files"].items():
    bp, tm = r["bpb"], r["time"]
    L += [f"### {f} ({r['orig_bytes']:,} bytes, sha256 {r['orig_sha256'][:12]}...)", "",
          "| method | bytes | bits/byte | ratio | round trip | compress s | decompress s |",
          "|---|---:|---:|---:|---|---:|---:|"]
    for k in ("gzip", "xz", "zstd"):
        L.append(f"| {k} | {r[k + '_bytes']:,} | {bp[k]:.3f} | {r['ratio'][k]:.2f} | sha ok | "
                 f"{tm['baseline_compress_s'][k]:.2f} | - |")
    L.append(f"| **JUWEL-zip** | **{r['jz_bytes']:,}** | **{bp['jz']:.3f}** | **{r['ratio']['jz']:.2f}** | "
             f"{'sha ok' if r['roundtrip_ok'] else 'FAIL'} | {tm['compress_wall_s']:.0f} (cpu {tm['compress_cpu_s']:.0f}) | "
             f"{tm['decompress_wall_s']:.0f} (cpu {tm['decompress_cpu_s']:.0f}) |")
    L.append(f"| JUWEL-zip + model ({MODEL_BYTES:,} B) | {r['jz_bytes'] + MODEL_BYTES:,} | {bp['jz_with_model']:.1f} | "
             f"{r['ratio']['jz_with_model']:.6f} | - | - | - |")
    g = r["gap"]
    L += ["", f"JUWEL-zip vs xz: {100 * r['jz_vs_xz_bytes_saved_frac']:+.1f}% bytes saved; peak RSS compress "
          f"{tm['compress_peak_rss_bytes'] / 2**20:.0f} MB / decompress {tm['decompress_peak_rss_bytes'] / 2**20:.0f} MB; "
          f"gap: measured {g['measured_bpb']:.4f}, ideal model {g['ideal_model_bpb_256']:.4f} (vocab {g['ideal_model_bpb_vocab']:.4f}), "
          f"coding+header overhead {g['coding_overhead_bpb']:.4f}, eval protocol on this file {g['eval_protocol_bpb_on_file']:.4f}, "
          f"light eval {g['reference_stream']} {g['reference_light_bpb']:.4f}.", ""]
(C2 / "RESULTS-C2.tables.md").write_text("\n".join(L) + "\n")
print(json.dumps(res["verdict"]))
