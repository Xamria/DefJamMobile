import os, json, hashlib, math, csv
from pathlib import Path
from collections import Counter, defaultdict
from statistics import median

BASE = Path(os.environ.get("BASE", ""))
ROOT = BASE.parent / "DEFJAM_STAGE02_FORMAT_ANALYSIS"
EXTRACT = ROOT / "extracted_big_containers"
EVIDENCE = ROOT / "evidence"
REPORTS = ROOT / "reports"
EVIDENCE.mkdir(exist_ok=True)
REPORTS.mkdir(exist_ok=True)

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def entropy(data):
    if not data:
        return 0.0
    c = Counter(data)
    n = len(data)
    return round(-sum((v/n)*math.log2(v/n) for v in c.values()), 4)

files = []
for p in EXTRACT.rglob("*"):
    if p.is_file() and p.suffix.lower() in (".ord", ".orl"):
        rel = str(p.relative_to(EXTRACT))
        data = p.read_bytes()
        files.append({
            "path": rel,
            "name": p.name,
            "stem": p.stem,
            "ext": p.suffix.lower(),
            "size": len(data),
            "sha256": sha256(p),
            "entropy": entropy(data),
            "prefix_64": data[:64].hex(),
            "prefix_256": data[:256].hex(),
            "markers": {
                x.hex(): [
                    i for i in range(len(data))
                    if data.startswith(x, i)
                ][:100]
                for x in (b"10\xfb", b"LF", b".data", b".shstrtab",
                          b".strtab", b".symtab", b".rel")
            }
        })

groups = defaultdict(dict)
for f in files:
    parent = str(Path(f["path"]).parent)
    groups[(parent, f["stem"])][f["ext"]] = f

pairs = []
unpaired = []
for key, g in groups.items():
    if ".ord" in g and ".orl" in g:
        a, b = g[".ord"], g[".orl"]
        pairs.append({
            "parent": key[0], "stem": key[1],
            "ord_size": a["size"], "orl_size": b["size"],
            "ord_hash": a["sha256"], "orl_hash": b["sha256"],
            "same_size": a["size"] == b["size"],
            "same_hash": a["sha256"] == b["sha256"],
            "ord_entropy": a["entropy"],
            "orl_entropy": b["entropy"],
            "ord_prefix": a["prefix_64"],
            "orl_prefix": b["prefix_64"]
        })
    else:
        unpaired.append({
            "parent": key[0], "stem": key[1],
            "extensions": sorted(g.keys())
        })

offset_blocks = {".ord": defaultdict(Counter), ".orl": defaultdict(Counter)}
for f in files:
    raw = bytes.fromhex(f["prefix_256"])
    for off in range(0, min(len(raw)-15, 256), 4):
        block = raw[off:off+16].hex()
        offset_blocks[f["ext"]][off][block] += 1

common = {}
for ext, offsets in offset_blocks.items():
    common[ext] = {}
    for off, counts in offsets.items():
        common[ext][str(off)] = [
            {"block": b, "count": n}
            for b, n in counts.most_common(15) if n > 1
        ]

result = {
    "files_scanned": len(files),
    "ord_files": sum(f["ext"] == ".ord" for f in files),
    "orl_files": sum(f["ext"] == ".orl" for f in files),
    "pairs_same_directory_and_stem": len(pairs),
    "unpaired_groups": len(unpaired),
    "identical_pair_hashes": sum(p["same_hash"] for p in pairs),
    "same_size_pairs": sum(p["same_size"] for p in pairs),
    "ord_sizes": [f["size"] for f in files if f["ext"] == ".ord"],
    "orl_sizes": [f["size"] for f in files if f["ext"] == ".orl"],
    "common_blocks_by_offset": common,
    "pairs": pairs,
    "unpaired": unpaired,
    "file_details": files
}

out = EVIDENCE / "DEEP_ORD_ORL_ANALYSIS.json"
out.write_text(json.dumps(result, indent=2), encoding="utf-8")

with (EVIDENCE / "DEEP_ORD_ORL_FILES.csv").open("w", newline="", encoding="utf-8") as fp:
    w = csv.DictWriter(fp, fieldnames=[
        "path", "size", "sha256", "entropy", "prefix_64"
    ])
    w.writeheader()
    for f in files:
        w.writerow({k: f[k] for k in w.fieldnames})

lines = [
    "# Deep ORD/ORL Analysis",
    "",
    f"- Files scanned: {len(files)}",
    f"- ORD: {result['ord_files']}",
    f"- ORL: {result['orl_files']}",
    f"- Pairs in same directory: {len(pairs)}",
    f"- Unpaired groups: {len(unpaired)}",
    f"- Identical hash pairs: {result['identical_pair_hashes']}",
    f"- Same-size pairs: {result['same_size_pairs']}",
    "",
    "## Size statistics"
]
for ext in (".ord", ".orl"):
    vals = [f["size"] for f in files if f["ext"] == ext]
    if vals:
        lines.append(
            f"- {ext}: min={min(vals)}, median={median(vals)}, max={max(vals)}"
        )
lines += ["", "## Most common blocks at fixed offsets"]
for ext, offsets in common.items():
    lines.append(f"\n### {ext}")
    for off, blocks in offsets.items():
        for b in blocks[:8]:
            lines.append(f"- Offset {off}: `{b['block']}` — {b['count']} files")
lines += ["", "## Sample file prefixes"]
for f in files[:12]:
    lines.append(f"\n### {f['path']}")
    lines.append(f"- Size: {f['size']}; entropy: {f['entropy']}")
    lines.append(f"- Prefix: `{f['prefix_64']}`")

report = REPORTS / "DEEP_ORD_ORL_ANALYSIS.md"
report.write_text("\n".join(lines), encoding="utf-8")

print("===== DEEP ORD/ORL ANALYSIS =====")
print("Files:", len(files))
print("ORD:", result["ord_files"])
print("ORL:", result["orl_files"])
print("Pairs in same directory:", len(pairs))
print("Unpaired groups:", len(unpaired))
print("Identical hashes:", result["identical_pair_hashes"])
print("Same-size pairs:", result["same_size_pairs"])
print("JSON:", out)
print("CSV:", EVIDENCE / "DEEP_ORD_ORL_FILES.csv")
print("Report:", report)
