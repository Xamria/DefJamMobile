import os, re, json, csv, math, struct, time, hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
GAME = Path.home() / "storage/shared/Download/Def.Jam.Fight.for.NY_PS2"
EXTRACTED = BASE / "extracted_big_containers"
OUT = BASE / "reports/deep_pass_02"
EVID = BASE / "evidence/deep_pass_02"
OUT.mkdir(parents=True, exist_ok=True)
EVID.mkdir(parents=True, exist_ok=True)

TARGET_EXT = {
    ".dat", ".asf", ".mus", ".abk", ".ast", ".mpc", ".mpf",
    ".ssh", ".hdr", ".irr", ".mnl", ".xml", ".ai", ".cli",
    ".evt", ".loc", ".jdi", ".pfx", ".sfn", ".sod", ".spy"
}
MARKERS = [
    b"SCHl", b"BNKl", b"ABKC", b"SHPS", b"10FB",
    b"RIFF", b"VAGp", b"@UTF", b"FORM", b"DATA",
    b"INFO", b"LIST", b"COMM", b"SEQU", b"MIDI",
    b"PCM ", b"ADPC", b"HEAD", b"BODY"
]
CHUNK = 1024 * 1024
START = time.time()

def entropy(b):
    if not b: return 0.0
    c = Counter(b)
    n = len(b)
    return round(-sum((v/n)*math.log2(v/n) for v in c.values()), 4)

def cstrings(b, minimum=4, limit=35):
    found = re.findall(rb"[\x20-\x7e]{%d,}" % minimum, b)
    return [x[:120].decode("ascii", "replace") for x in found[:limit]]

def marker_scan(path, size):
    found = defaultdict(list)
    tail = b""
    base = 0
    try:
        with path.open("rb") as f:
            while True:
                block = f.read(CHUNK)
                if not block: break
                data = tail + block
                origin = base - len(tail)
                for m in MARKERS:
                    start = 0
                    while True:
                        i = data.find(m, start)
                        if i < 0: break
                        pos = origin + i
                        if len(found[m.decode("ascii")]) < 200:
                            found[m.decode("ascii")].append(pos)
                        start = i + 1
                tail = data[-16:]
                base += len(block)
    except Exception as e:
        return {"_error": str(e)}
    return dict(found)

def word_fields(head):
    result = []
    for off in range(0, min(len(head)-3, 128), 4):
        le = struct.unpack_from("<I", head, off)[0]
        be = struct.unpack_from(">I", head, off)[0]
        result.append({
            "offset": off,
            "le": le,
            "be": be,
            "le_hex": f"{le:08x}",
            "be_hex": f"{be:08x}"
        })
    return result

def entropy_windows(path):
    vals = []
    with path.open("rb") as f:
        offset = 0
        while True:
            b = f.read(4096)
            if not b: break
            vals.append({"offset": offset, "entropy": entropy(b), "bytes": len(b)})
            offset += len(b)
            if len(vals) >= 4096: break
    if not vals: return {}
    es = [x["entropy"] for x in vals]
    return {
        "windows": len(vals),
        "min": min(es), "max": max(es),
        "mean": round(sum(es)/len(es), 4),
        "first_16": vals[:16],
        "last": vals[-1]
    }

roots = []
if GAME.is_dir(): roots.append(("ORIGINAL_GAME", GAME))
if EXTRACTED.is_dir(): roots.append(("EXTRACTED_BIG", EXTRACTED))

records = []
xml_records = []
errors = []
ext_counts = Counter()
header_groups = defaultdict(Counter)
field_values = defaultdict(lambda: defaultdict(Counter))
file_count = 0
total_bytes = 0
unique_hashes = set()

for label, root in roots:
    for folder, dirs, files in os.walk(root):
        dirs.sort()
        files.sort()
        for name in files:
            p = Path(folder) / name
            ext = p.suffix.lower()
            if ext not in TARGET_EXT:
                continue
            try:
                size = p.stat().st_size
                with p.open("rb") as f:
                    head = f.read(512)
                sha = hashlib.sha256(head + str(size).encode()).hexdigest()
                unique_hashes.add(sha)
                file_count += 1
                total_bytes += size
                ext_counts[ext] += 1

                markers = marker_scan(p, size)
                fields = word_fields(head)
                header_groups[ext][head[:16].hex()] += 1

                for field in fields:
                    field_values[ext][field["offset"]][field["le_hex"]] += 1

                entropy_data = entropy_windows(p)
                row = {
                    "root": label,
                    "path": p.relative_to(root).as_posix(),
                    "extension": ext,
                    "size": size,
                    "sha256_header_size_fingerprint": sha,
                    "header_128": head[:128].hex(),
                    "header_strings": cstrings(head),
                    "word_fields_le_be": fields,
                    "markers_full_file": markers,
                    "entropy_profile": entropy_data
                }
                records.append(row)

                if ext == ".xml" or head.lstrip(b"\xef\xbb\xbf \t\r\n").startswith(b"<"):
                    xr = {"root": label, "path": row["path"], "size": size}
                    try:
                        if size > 64 * 1024 * 1024:
                            raise ValueError("XML exceeds 64 MiB safety limit")
                        raw = p.read_bytes()
                        root_xml = ET.fromstring(raw)
                        tags, attrs, values = Counter(), Counter(), Counter()
                        examples = defaultdict(list)
                        for elem in root_xml.iter():
                            tags[elem.tag] += 1
                            attrs.update(elem.attrib.keys())
                            if elem.text and elem.text.strip():
                                values[elem.tag] += 1
                                if len(examples[elem.tag]) < 3:
                                    examples[elem.tag].append(elem.text.strip()[:120])
                        xr.update({
                            "status": "VALID_XML",
                            "root_tag": root_xml.tag,
                            "element_count": sum(tags.values()),
                            "unique_tags": len(tags),
                            "tags": tags.most_common(100),
                            "attributes": attrs.most_common(80),
                            "text_element_counts": values.most_common(50),
                            "text_examples": dict(examples),
                            "sha256": hashlib.sha256(raw).hexdigest()
                        })
                    except Exception as e:
                        xr.update({"status": "XML_PARSE_FAILED_OR_NOT_XML", "error": str(e)[:300]})
                    xml_records.append(xr)

            except Exception as e:
                errors.append({"root": label, "path": str(p), "error": repr(e)})

# File-level report.
with (OUT / "DEEP_FORMAT_RECORDS.json").open("w") as f:
    json.dump(records, f, indent=2, ensure_ascii=False)
with (OUT / "DEEP_XML_ANALYSIS.json").open("w") as f:
    json.dump(xml_records, f, indent=2, ensure_ascii=False)

# Compact CSV for grouping.
with (OUT / "FORMAT_HEADER_GROUPS.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["extension", "header16", "count"])
    for ext, counts in sorted(header_groups.items()):
        for sig, n in counts.most_common():
            w.writerow([ext, sig, n])

# Candidate field correlations: values shared by at least 70% of files per extension.
correlations = {}
for ext, offsets in field_values.items():
    nfiles = ext_counts[ext]
    rows = []
    for off, counts in sorted(offsets.items()):
        common = counts.most_common(8)
        if common and common[0][1] >= max(3, int(nfiles * 0.70)):
            rows.append({
                "offset": off,
                "dominant_le_values": [
                    {"hex": v, "count": n, "ratio": round(n/nfiles, 4)}
                    for v,n in common
                ]
            })
    correlations[ext] = rows

(OUT / "COMMON_HEADER_FIELD_VALUES.json").write_text(
    json.dumps(correlations, indent=2, ensure_ascii=False)
)
(EVID / "DEEP_PASS_02_ERRORS.json").write_text(
    json.dumps(errors, indent=2, ensure_ascii=False)
)

# Summary.
valid_xml = sum(x.get("status") == "VALID_XML" for x in xml_records)
summary = {
    "pass": "STAGE02_DEEP_PASS_02",
    "target_extensions": sorted(TARGET_EXT),
    "files_analyzed": file_count,
    "total_bytes_analyzed": total_bytes,
    "header_size_fingerprints": len(unique_hashes),
    "extension_counts": dict(ext_counts.most_common()),
    "xml_candidates": len(xml_records),
    "valid_xml": valid_xml,
    "xml_parse_failures_or_non_xml": len(xml_records)-valid_xml,
    "errors": len(errors),
    "elapsed_seconds": round(time.time()-START, 2),
    "outputs": [
        "DEEP_FORMAT_RECORDS.json",
        "DEEP_XML_ANALYSIS.json",
        "FORMAT_HEADER_GROUPS.csv",
        "COMMON_HEADER_FIELD_VALUES.json"
    ],
    "limitations": [
        "Header integer correlations are candidates, not proven field semantics.",
        "Marker positions are capped at 200 occurrences per marker per file.",
        "Entropy profile samples 4 KiB windows, up to 4096 windows per file.",
        "XML parsing confirms syntax only, not game-engine semantics.",
        "Header-size fingerprints are not full-file duplicate hashes."
    ]
}
(EVID / "DEEP_PASS_02_SUMMARY.json").write_text(
    json.dumps(summary, indent=2, ensure_ascii=False)
)

md = [
    "# Stage 2 — Deep Pass 02",
    "",
    f"- Files analyzed: **{file_count:,}**",
    f"- Bytes represented: **{total_bytes:,}**",
    f"- XML candidates: **{len(xml_records)}**",
    f"- Valid XML: **{valid_xml}**",
    f"- Errors: **{len(errors)}**",
    f"- Elapsed: **{summary['elapsed_seconds']} sec**",
    "",
    "## Files by extension"
]
for ext, n in ext_counts.most_common():
    md.append(f"- `{ext}`: {n:,}")
md += ["", "## XML root elements", ""]
roots_count = Counter(x.get("root_tag", "UNPARSED") for x in xml_records if x.get("status") == "VALID_XML")
for tag, n in roots_count.most_common(50):
    md.append(f"- `{tag}`: {n}")
md += [
    "",
    "## Interpretation limits",
    "",
    "Repeated header values and markers are structural clues only.",
    "No field is assigned semantic meaning without cross-file validation.",
    "No original resource was modified."
]
(OUT / "DEEP_PASS_02_REPORT.md").write_text("\n".join(md), encoding="utf-8")

print("===== STAGE 2 DEEP PASS 02 COMPLETE =====")
print("Files:", file_count)
print("Bytes:", total_bytes)
print("XML candidates / valid:", len(xml_records), "/", valid_xml)
print("Errors:", len(errors))
print("Elapsed:", summary["elapsed_seconds"])
print("Extension counts:")
for ext, n in ext_counts.most_common():
    print(f"  {ext}: {n}")
print("REPORT:", OUT / "DEEP_PASS_02_REPORT.md")
print("SUMMARY:", EVID / "DEEP_PASS_02_SUMMARY.json")
