import os, json, csv, hashlib, struct, collections, statistics
from pathlib import Path
import xml.etree.ElementTree as ET

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
GAME = Path.home() / "storage/shared/Download/Def.Jam.Fight.for.NY_PS2"
EXTRACTED = BASE / "extracted_big_containers"
OUT = BASE / "reports/deep_pass_03"
EVID = BASE / "evidence/deep_pass_03"

EXTS = {
    ".abk", ".asf", ".dat", ".ast", ".mus", ".ssh",
    ".hdr", ".irr", ".mnl", ".mpc", ".mpf", ".pfx",
    ".ai", ".cli", ".evt", ".loc", ".jdi", ".sfn",
    ".sod", ".spy", ".xml"
}

MARKERS = [
    b"SCHl", b"BNKl", b"ABKC", b"SHPS", b"\x10\xfb",
    b"RIFF", b"VAGp", b"@UTF", b"FORM", b"DATA",
    b"INFO", b"LIST", b"COMM", b"SEQU", b"MIDI",
    b"PCM ", b"ADPC", b"HEAD", b"BODY"
]

def sha(b):
    return hashlib.sha256(b).hexdigest()

def printable(b):
    return "".join(chr(x) if 32 <= x < 127 else "." for x in b)

def find_markers(data):
    result = {}
    for m in MARKERS:
        positions = []
        start = 0
        while len(positions) < 100:
            p = data.find(m, start)
            if p < 0:
                break
            positions.append(p)
            start = p + 1
        if positions:
            result[m.decode("latin1", "replace")] = positions
    return result

def parse_xml(path):
    raw = path.read_bytes()
    attempts = ["utf-8-sig", "utf-16", "cp1252", "latin1"]
    for enc in attempts:
        try:
            root = ET.fromstring(raw.decode(enc))
            tags = collections.Counter(
                e.tag.split("}")[-1] for e in root.iter()
            )
            return {
                "valid": True,
                "encoding": enc,
                "root": root.tag.split("}")[-1],
                "elements": sum(tags.values()),
                "unique_tags": len(tags),
                "top_tags": tags.most_common(25)
            }
        except Exception:
            pass
    return {"valid": False, "reason": "parse_failed_all_encodings"}

def inspect_file(path, root_name):
    size = path.stat().st_size
    with path.open("rb") as f:
        head = f.read(256)
        f.seek(0)
        data = f.read()

    rec = {
        "root": root_name,
        "path": str(path),
        "name": path.name,
        "ext": path.suffix.lower(),
        "size": size,
        "sha256": sha(data),
        "header_16": head[:16].hex(),
        "header_32": head[:32].hex(),
        "header_ascii": printable(head[:64]),
        "entropy_sample": None,
        "markers": find_markers(data),
    }

    if data:
        sample = data[:min(len(data), 1024 * 1024)]
        counts = collections.Counter(sample)
        n = len(sample)
        import math
        rec["entropy_sample"] = round(
            -sum((v/n) * math.log2(v/n) for v in counts.values()), 4
        )

    if rec["ext"] == ".abk":
        rec["abkc_fields"] = [
            {
                "offset": i,
                "hex": data[i:i+4].hex(),
                "u16le": int.from_bytes(data[i:i+2], "little"),
                "u16be": int.from_bytes(data[i:i+2], "big"),
                "u32le": int.from_bytes(data[i:i+4], "little"),
                "u32be": int.from_bytes(data[i:i+4], "big")
            }
            for i in range(0, min(64, len(data)-3), 2)
        ]

    if rec["ext"] in (".asf", ".dat", ".ast", ".mus"):
        rec["schl_chunks"] = []
        for marker, positions in rec["markers"].items():
            if marker == "SCHl":
                for p in positions[:30]:
                    chunk = data[p:p+16]
                    rec["schl_chunks"].append({
                        "offset": p,
                        "bytes": chunk.hex(),
                        "length_le_at_plus4":
                            int.from_bytes(data[p+4:p+8], "little")
                            if p+8 <= len(data) else None,
                        "length_be_at_plus4":
                            int.from_bytes(data[p+4:p+8], "big")
                            if p+8 <= len(data) else None
                    })

    if rec["ext"] == ".ssh":
        rec["shps_at_0"] = data[:4] == b"SHPS"
        rec["shps_at_6"] = data[6:10] == b"SHPS"
        rec["prefix_6"] = data[:6].hex()
        rec["after_shps_16"] = data[10:26].hex()

    if rec["ext"] == ".xml":
        rec["xml"] = parse_xml(path)

    return rec

files = []
errors = []

for root_name, root in [("original", GAME), ("extracted", EXTRACTED)]:
    if not root.exists():
        continue
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in EXTS:
            continue
        try:
            files.append(inspect_file(p, root_name))
        except Exception as e:
            errors.append({"path": str(p), "error": repr(e)})

# Summary by extension and exact header
by_ext = collections.defaultdict(list)
header_groups = collections.defaultdict(collections.Counter)
size_groups = collections.defaultdict(collections.Counter)
marker_ext = collections.defaultdict(collections.Counter)
for r in files:
    ext = r["ext"]
    by_ext[ext].append(r)
    header_groups[ext][r["header_32"]] += 1
    size_groups[ext][r["size"]] += 1
    for marker in r["markers"]:
        marker_ext[ext][marker] += 1

summary = {
    "pass": "STAGE02_DEEP_PASS_03",
    "files": len(files),
    "errors": len(errors),
    "extensions": {},
    "marker_counts_by_extension": {
        e: dict(c) for e, c in marker_ext.items()
    }
}

for ext, rows in sorted(by_ext.items()):
    sizes = [r["size"] for r in rows]
    summary["extensions"][ext] = {
        "count": len(rows),
        "total_bytes": sum(sizes),
        "min_size": min(sizes),
        "max_size": max(sizes),
        "median_size": statistics.median(sizes),
        "unique_sizes": len(set(sizes)),
        "unique_sha256": len(set(r["sha256"] for r in rows)),
        "top_headers": header_groups[ext].most_common(12),
        "top_sizes": size_groups[ext].most_common(15),
    }

# XML root and encoding report
xml_summary = collections.Counter()
xml_examples = []
for r in by_ext.get(".xml", []):
    x = r.get("xml", {})
    key = (
        "VALID:" + str(x.get("root")) + ":" + str(x.get("encoding"))
        if x.get("valid") else "INVALID"
    )
    xml_summary[key] += 1
    if len(xml_examples) < 100:
        xml_examples.append({
            "path": r["path"],
            "size": r["size"],
            "header": r["header_32"],
            "result": x
        })

# Representative samples: smallest, median, largest and rare headers
samples = {}
for ext, rows in sorted(by_ext.items()):
    rows = sorted(rows, key=lambda x: x["size"])
    chosen = []
    if rows:
        chosen.extend([rows[0], rows[len(rows)//2], rows[-1]])
    seen = {r["path"] for r in chosen}
    for hdr, count in header_groups[ext].most_common():
        if len(chosen) >= 12:
            break
        candidate = next((r for r in rows if r["header_32"] == hdr
                          and r["path"] not in seen), None)
        if candidate:
            chosen.append(candidate)
            seen.add(candidate["path"])
    samples[ext] = chosen

# Cross-extension exact hash relationships
hash_map = collections.defaultdict(list)
for r in files:
    hash_map[r["sha256"]].append({
        "ext": r["ext"], "path": r["path"], "size": r["size"]
    })
cross_extension_duplicates = []
for h, items in hash_map.items():
    if len(items) > 1 and len(set(x["ext"] for x in items)) > 1:
        cross_extension_duplicates.append({
            "sha256": h, "files": items
        })

(OUT / "DEEP_PASS_03_SUMMARY.json").write_text(
    json.dumps(summary, indent=2), encoding="utf-8"
)
(OUT / "DEEP_PASS_03_SAMPLES.json").write_text(
    json.dumps(samples, indent=2), encoding="utf-8"
)
(OUT / "DEEP_PASS_03_XML.json").write_text(
    json.dumps({
        "root_encoding_counts": dict(xml_summary),
        "examples": xml_examples
    }, indent=2), encoding="utf-8"
)
(OUT / "CROSS_EXTENSION_DUPLICATES.json").write_text(
    json.dumps(cross_extension_duplicates, indent=2), encoding="utf-8"
)
(OUT / "DEEP_PASS_03_RECORDS.json").write_text(
    json.dumps(files, indent=2), encoding="utf-8"
)
(EVID / "DEEP_PASS_03_ERRORS.json").write_text(
    json.dumps(errors, indent=2), encoding="utf-8"
)

with (OUT / "DEEP_PASS_03_SIZE_HEADER_TABLE.csv").open(
    "w", newline="", encoding="utf-8"
) as f:
    w = csv.writer(f)
    w.writerow(["extension", "header32", "count", "size", "size_count"])
    for ext in sorted(by_ext):
        for hdr, count in header_groups[ext].most_common():
            w.writerow([ext, hdr, count, "", ""])
        for size, count in size_groups[ext].most_common():
            w.writerow([ext, "", "", size, count])

report = [
    "# Stage 2 — Deep Pass 03",
    "",
    f"- Files: **{len(files)}**",
    f"- Errors: **{len(errors)}**",
    f"- Cross-extension exact duplicates: **{len(cross_extension_duplicates)}**",
    "",
    "## Extension summary",
]
for ext, x in sorted(summary["extensions"].items()):
    report.append(
        f"- `{ext}`: {x['count']} files; {x['total_bytes']:,} bytes; "
        f"{x['unique_sha256']} unique hashes; "
        f"{x['unique_sizes']} unique sizes"
    )
report += ["", "## XML results"]
for k, v in xml_summary.most_common():
    report.append(f"- {k}: {v}")
report += ["", "## Marker counts"]
for ext, marks in sorted(summary["marker_counts_by_extension"].items()):
    report.append(f"- `{ext}`: " + ", ".join(
        f"{k}={v}" for k, v in sorted(marks.items())
    ))
(OUT / "DEEP_PASS_03_REPORT.md").write_text(
    "\n".join(report) + "\n", encoding="utf-8"
)

print("DEEP PASS 03 COMPLETE")
print("Files:", len(files))
print("Errors:", len(errors))
print("Cross-extension duplicates:", len(cross_extension_duplicates))
print("Output:", OUT)
