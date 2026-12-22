import json, re, csv, time, hashlib
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as ET

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_refpack_xml"
OUT = BASE / "reports/deep_pass_05"
OUT.mkdir(parents=True, exist_ok=True)

TARGETS = {
    "tendencies", "artficial_intelligence", "trigger_list",
    "tendency_list", "behavior", "attribute_list",
    "stageobjects", "stageenvironment", "environmentattack",
    "stageweapon", "weapondatas", "weapon", "object",
    "geometry", "animation", "morph", "camera",
    "comb", "skill", "taunt", "fly_in", "transition",
    "partslist", "blazin", "blazin_ko", "icrowd",
    "feflow", "team_introlist", "tauntslist"
}

files = sorted(p for p in ROOT.rglob("*") if p.is_file())
summary = {
    "files": len(files),
    "parsed": 0,
    "parse_errors": 0,
    "structured_records": 0,
    "nonstandard_files": [],
}
roots = Counter()
tags = Counter()
records_by_tag = Counter()
errors = []
start = time.time()

jsonl_path = OUT / "STRUCTURED_GAME_DATA.jsonl"

with jsonl_path.open("w", encoding="utf-8") as jf:
    for i, path in enumerate(files, 1):
        rel = str(path.relative_to(ROOT))
        raw = path.read_bytes()

        try:
            root = ET.fromstring(raw)
            summary["parsed"] += 1
            roots[root.tag] += 1

            for node in root.iter():
                tag = node.tag
                tags[tag] += 1

                if tag.lower() not in TARGETS:
                    continue

                children = {}
                for child in list(node):
                    value = (child.text or "").strip()
                    if len(value) > 500:
                        value = value[:500]
                    if child.tag in children:
                        if not isinstance(children[child.tag], list):
                            children[child.tag] = [children[child.tag]]
                        children[child.tag].append(value)
                    else:
                        children[child.tag] = value

                text = (node.text or "").strip()
                record = {
                    "file": rel,
                    "tag": tag,
                    "attributes": dict(node.attrib),
                    "text": text[:1000],
                    "children": children,
                }

                jf.write(json.dumps(record, ensure_ascii=False) + "\n")
                records_by_tag[tag] += 1
                summary["structured_records"] += 1

        except Exception as e:
            summary["parse_errors"] += 1
            sample = raw[:12000].decode("cp932", "replace")
            markers = re.findall(r"<\?[\s\S]{0,300}?\?>", sample)

            summary["nonstandard_files"].append({
                "file": rel,
                "size": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "error": str(e)[:250],
                "custom_comments": markers[:15],
                "preview": sample[:1500],
            })

        if i % 100 == 0:
            print(f"Processed {i}/{len(files)}")

summary.update({
    "root_tags": roots.most_common(),
    "all_tag_counts": tags.most_common(),
    "structured_tag_counts": records_by_tag.most_common(),
    "elapsed_seconds": round(time.time() - start, 2),
})

(OUT / "DEEP_PASS_05_SUMMARY.json").write_text(
    json.dumps(summary, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

(OUT / "NONSTANDARD_XML_DIAGNOSTICS.json").write_text(
    json.dumps(summary["nonstandard_files"], indent=2, ensure_ascii=False),
    encoding="utf-8"
)

with (OUT / "STRUCTURED_TAG_COUNTS.csv").open(
    "w", encoding="utf-8", newline=""
) as f:
    w = csv.writer(f)
    w.writerow(["tag", "count"])
    w.writerows(records_by_tag.most_common())

print("\n===== DEEP PASS 05 =====")
print(json.dumps({
    "files": summary["files"],
    "parsed": summary["parsed"],
    "parse_errors": summary["parse_errors"],
    "structured_records": summary["structured_records"],
    "structured_tags": records_by_tag.most_common(),
    "elapsed_seconds": summary["elapsed_seconds"],
}, indent=2, ensure_ascii=False))

print("\nReports:", OUT)
print("Structured data:", jsonl_path)
