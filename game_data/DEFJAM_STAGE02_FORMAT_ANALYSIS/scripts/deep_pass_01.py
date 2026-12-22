import os, re, json, csv, math, hashlib, struct, time
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
GAME = Path.home() / "storage/shared/Download/Def.Jam.Fight.for.NY_PS2"
EXTRACTED = BASE / "extracted_big_containers"
OUT = BASE / "reports" / "deep_pass_01"
EVIDENCE = BASE / "evidence" / "deep_pass_01"
OUT.mkdir(parents=True, exist_ok=True)
EVIDENCE.mkdir(parents=True, exist_ok=True)

MAX_SAMPLE = 262144
MAX_XML = 16 * 1024 * 1024
START = time.time()

def entropy(data):
    if not data:
        return 0.0
    c = Counter(data)
    n = len(data)
    return round(-sum((v/n)*math.log2(v/n) for v in c.values()), 4)

def strings(data, minimum=5, limit=80):
    found = re.findall(rb"[\x20-\x7e]{%d,}" % minimum, data)
    return [x[:160].decode("ascii", "replace") for x in found[:limit]]

def classify(ext, head):
    if head.startswith(b"\x7fELF"): return "ELF"
    if head.startswith((b"BIGF", b"BIG4")): return "BIG_CONTAINER"
    if head.startswith(b"SCHl"): return "EA_AUDIO_SCHL_CANDIDATE"
    if head.startswith(b"BNKl"): return "EA_AUDIO_BNKL_CANDIDATE"
    if head.startswith(b"ABKC"): return "EA_AUDIO_ABKC_CANDIDATE"
    if head.startswith(b"MPC"): return "MPC_CANDIDATE"
    if head.startswith(b"SHPS"): return "SHPS_AT_0"
    if len(head) >= 10 and head[6:10] == b"SHPS": return "SHPS_AT_6"
    if head.startswith(b"\x10\xfb"): return "REFPACK"
    if head.startswith(b"<?xml") or head.lstrip(b"\xef\xbb\xbf \t\r\n").startswith(b"<"):
        return "XML_OR_TEXT_CANDIDATE"
    if head.startswith(b"RIFF"): return "RIFF"
    if head.startswith(b"OggS"): return "OGG"
    if head.startswith(b"\x00\x00\x01\xba"): return "MPEG_PS"
    if head.startswith(b"\x00\x00\x01\xb3"): return "MPEG_VIDEO"
    if head.startswith(b"FORM"): return "IFF_FORM"
    if head.startswith(b"ID3"): return "MP3_ID3"
    if head.startswith(b"fLaC"): return "FLAC"
    if head.startswith(b"\x89PNG\r\n\x1a\n"): return "PNG"
    if head.startswith(b"\xff\xd8\xff"): return "JPEG"
    if head.startswith(b"DDS "): return "DDS"
    if head.startswith(b"BM"): return "BMP_CANDIDATE"
    if head.startswith(b"PK\x03\x04"): return "ZIP"
    if head.startswith(b"\x1f\x8b"): return "GZIP"
    if head.startswith(b"@UTF"): return "CRI_UTF_CANDIDATE"
    if head.startswith(b"VAGp"): return "SONY_VAG"
    if head.startswith(b"PS2D"): return "PS2D_CANDIDATE"
    if ext in (".xml", ".txt", ".ini", ".cfg"): return "TEXT_BY_EXTENSION_ONLY"
    return "UNKNOWN_BINARY_OR_CUSTOM"

def safe_rel(p, root):
    try: return p.relative_to(root).as_posix()
    except Exception: return str(p)

roots = []
if GAME.is_dir(): roots.append(("ORIGINAL_GAME", GAME))
if EXTRACTED.is_dir(): roots.append(("EXTRACTED_BIG", EXTRACTED))
if not roots:
    raise SystemExit("ERROR: не найдены ни папка игры, ни extracted_big_containers")

rows = []
ext_stats = defaultdict(lambda: Counter())
family_stats = Counter()
prefix_stats = defaultdict(Counter)
xml_rows = []
audio_rows = []
unknown_rows = []
errors = []
total_bytes = 0
total_files = 0
seen_paths = set()

for root_label, root in roots:
    for folder, dirs, files in os.walk(root):
        dirs.sort()
        files.sort()
        for filename in files:
            p = Path(folder) / filename
            try:
                key = str(p.resolve())
                if key in seen_paths: continue
                seen_paths.add(key)
                size = p.stat().st_size
                with p.open("rb") as f:
                    head = f.read(4096)
                    f.seek(0)
                    sample = f.read(MAX_SAMPLE)
                ext = p.suffix.lower() or "[no extension]"
                family = classify(ext, head)
                total_files += 1
                total_bytes += size
                family_stats[family] += 1
                es = ext_stats[ext]
                es["count"] += 1
                es["bytes"] += size
                es[family] += 1
                prefix_stats[ext][head[:16].hex()] += 1

                row = {
                    "root": root_label,
                    "path": safe_rel(p, root),
                    "extension": ext,
                    "size": size,
                    "family": family,
                    "header_16": head[:16].hex(),
                    "header_32": head[:32].hex(),
                    "entropy_first_sample": entropy(sample[:4096]),
                    "sample_bytes": len(sample),
                    "strings_sample": strings(sample, limit=30),
                }

                # Дополнительный анализ потенциальных аудиоформатов.
                if family.startswith("EA_AUDIO") or ext in (".dat", ".asf", ".mus", ".abk"):
                    markers = {}
                    for marker in (b"SCHl", b"BNKl", b"ABKC", b"SHPS", b"RIFF", b"VAGp"):
                        positions = [m.start() for m in re.finditer(re.escape(marker), sample)]
                        if positions:
                            markers[marker.decode("ascii")] = positions[:100]
                    audio_rows.append({
                        "path": row["path"], "root": root_label, "extension": ext,
                        "size": size, "family": family,
                        "markers_in_sample": markers,
                        "header_128": head[:128].hex(),
                        "strings": row["strings_sample"][:20],
                    })

                # XML: настоящий разбор, только если размер безопасен.
                if family in ("XML_OR_TEXT_CANDIDATE", "TEXT_BY_EXTENSION_ONLY") or ext == ".xml":
                    if size <= MAX_XML:
                        try:
                            raw = p.read_bytes()
                            root_xml = ET.fromstring(raw)
                            tags = Counter()
                            attrs = Counter()
                            for elem in root_xml.iter():
                                tags[elem.tag] += 1
                                attrs.update(elem.attrib.keys())
                            xml_rows.append({
                                "path": row["path"], "root": root_label, "size": size,
                                "parse": "VALID_XML",
                                "root_tag": root_xml.tag,
                                "element_count": sum(tags.values()),
                                "unique_tags": len(tags),
                                "top_tags": tags.most_common(40),
                                "top_attributes": attrs.most_common(40),
                                "encoding_declaration": raw[:160].decode("ascii", "replace"),
                            })
                        except Exception as e:
                            if ext == ".xml" or family == "XML_OR_TEXT_CANDIDATE":
                                xml_rows.append({
                                    "path": row["path"], "root": root_label, "size": size,
                                    "parse": "NOT_VALID_XML_OR_PARSE_ERROR",
                                    "error": str(e)[:300],
                                    "header": head[:128].hex(),
                                    "strings": strings(sample, limit=30),
                                })
                    else:
                        xml_rows.append({
                            "path": row["path"], "root": root_label, "size": size,
                            "parse": "SKIPPED_OVER_16MB"
                        })

                if family == "UNKNOWN_BINARY_OR_CUSTOM":
                    unknown_rows.append({
                        "path": row["path"], "root": root_label,
                        "extension": ext, "size": size,
                        "header_64": head[:64].hex(),
                        "entropy": row["entropy_first_sample"],
                        "strings": row["strings_sample"][:20],
                    })

                rows.append(row)
            except Exception as e:
                errors.append({"path": str(p), "error": repr(e)})

# Таблицы статистики.
with (OUT / "FILE_LEVEL_ANALYSIS.csv").open("w", newline="", encoding="utf-8") as f:
    fields = ["root","path","extension","size","family","header_16","header_32",
              "entropy_first_sample","sample_bytes","strings_sample"]
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in rows:
        x = dict(r)
        x["strings_sample"] = " | ".join(x["strings_sample"])
        w.writerow(x)

with (OUT / "EXTENSION_SUMMARY.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["extension","files","total_bytes","families"])
    for ext, c in sorted(ext_stats.items(), key=lambda x: (-x[1]["count"], x[0])):
        fam = "; ".join(f"{k}={v}" for k,v in c.items() if k not in ("count","bytes"))
        w.writerow([ext,c["count"],c["bytes"],fam])

with (OUT / "SIGNATURE_PREFIXES.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["extension","header16_hex","count"])
    for ext, counts in sorted(prefix_stats.items()):
        for sig,n in counts.most_common():
            w.writerow([ext,sig,n])

(OUT / "XML_STRUCTURES.json").write_text(json.dumps(xml_rows, indent=2, ensure_ascii=False))
(OUT / "AUDIO_FORMAT_CANDIDATES.json").write_text(json.dumps(audio_rows, indent=2, ensure_ascii=False))
(OUT / "UNKNOWN_BINARY_CANDIDATES.json").write_text(json.dumps(unknown_rows, indent=2, ensure_ascii=False))
(EVIDENCE / "FILE_SCAN_ERRORS.json").write_text(json.dumps(errors, indent=2, ensure_ascii=False))

summary = {
    "pass": "STAGE02_DEEP_PASS_01",
    "roots": [{"label": n, "path": str(p)} for n,p in roots],
    "files_scanned": total_files,
    "total_file_bytes": total_bytes,
    "elapsed_seconds": round(time.time()-START, 2),
    "family_counts": dict(family_stats.most_common()),
    "extension_counts": {
        ext: {"files": c["count"], "bytes": c["bytes"]}
        for ext,c in sorted(ext_stats.items())
    },
    "xml_files_examined": len(xml_rows),
    "xml_valid": sum(x["parse"] == "VALID_XML" for x in xml_rows),
    "audio_candidates": len(audio_rows),
    "unknown_binary_candidates": len(unknown_rows),
    "errors": len(errors),
    "outputs": [
        "FILE_LEVEL_ANALYSIS.csv", "EXTENSION_SUMMARY.csv",
        "SIGNATURE_PREFIXES.csv", "XML_STRUCTURES.json",
        "AUDIO_FORMAT_CANDIDATES.json", "UNKNOWN_BINARY_CANDIDATES.json"
    ]
}
(EVIDENCE / "DEEP_PASS_01_SUMMARY.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))

md = [
    "# Stage 2 — Deep Pass 01",
    "",
    f"- Files scanned: **{total_files:,}**",
    f"- Total file bytes: **{total_bytes:,}**",
    f"- Elapsed seconds: **{summary['elapsed_seconds']}**",
    f"- XML files examined: **{len(xml_rows)}**; valid XML: **{summary['xml_valid']}**",
    f"- Audio-format candidates: **{len(audio_rows)}**",
    f"- Unknown binary candidates: **{len(unknown_rows)}**",
    f"- Read/analysis errors: **{len(errors)}**",
    "",
    "## Signature families",
    ""
]
for k,v in family_stats.most_common():
    md.append(f"- `{k}`: {v:,}")
md += ["", "## Important limitations", "",
       "- Signature classification is preliminary, not proof of a complete format specification.",
       "- Audio markers were searched only in the first 256 KiB of each candidate.",
       "- XML files larger than 16 MiB were not parsed.",
       "- Unknown binary files are grouped by extension, header prefix and sample characteristics; no structure is declared decoded without validation.",
       "- Existing ELF and BIGF/BIG4 validation artifacts were not modified.",
       ""]
(OUT / "DEEP_PASS_01_REPORT.md").write_text("\n".join(md), encoding="utf-8")

print("===== STAGE 2 DEEP PASS 01 COMPLETE =====")
print("Files scanned:", total_files)
print("Bytes represented:", total_bytes)
print("Elapsed seconds:", summary["elapsed_seconds"])
print("XML examined / valid:", len(xml_rows), "/", summary["xml_valid"])
print("Audio candidates:", len(audio_rows))
print("Unknown binary candidates:", len(unknown_rows))
print("Errors:", len(errors))
print("Family counts:")
for k,v in family_stats.most_common():
    print(f"  {k}: {v}")
print("REPORT:", OUT / "DEEP_PASS_01_REPORT.md")
print("SUMMARY:", EVIDENCE / "DEEP_PASS_01_SUMMARY.json")
