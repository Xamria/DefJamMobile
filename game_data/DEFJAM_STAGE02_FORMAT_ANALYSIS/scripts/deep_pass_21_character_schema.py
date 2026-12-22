import re, json, csv, hashlib
from pathlib import Path
from collections import Counter, defaultdict
import xml.etree.ElementTree as ET

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
OUT = BASE / "reports/deep_pass_21"
OUT.mkdir(parents=True, exist_ok=True)

ROOTS = [
    BASE / "extracted_refpack_xml",
    BASE / "extracted_big_containers"
]

TARGETS = {
    "characterlist", "member", "ubody", "lbody", "lhand",
    "rhand", "acce", "shoes", "skin", "upper_power",
    "lower_power", "speed", "toughness", "health", "charisma",
    "name", "parts", "head", "model", "geom"
}

def tagname(x):
    return x.rsplit("}", 1)[-1].lower()

def parse_xml(data):
    data = re.sub(rb"^\s*<\?xml[^>]*\?>", b"", data, count=1)
    try:
        return ET.fromstring(data), "direct"
    except Exception:
        return ET.fromstring(b"<_wrapper>" + data + b"</_wrapper>"), "wrapped"

def describe(el):
    return {
        "tag": tagname(el.tag),
        "attributes": dict(el.attrib),
        "text": (el.text or "").strip()[:180],
        "children": [tagname(c.tag) for c in list(el)[:30]]
    }

files = []
for root in ROOTS:
    if root.exists():
        files.extend((root, p) for p in root.rglob("*.xml") if p.is_file())

file_results = []
global_tags = Counter()
target_files = defaultdict(list)
errors = []
createplayer = []

for root, path in files:
    rel = str(path.relative_to(root))
    try:
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()

        if path.name.lower() == "createplayer_parts.xml":
            createplayer.append({
                "root": root.name,
                "path": rel,
                "size": len(data),
                "sha256": digest,
                "header": data[:100].decode("utf-8", "replace")
            })

        # Fast tag inventory, including files that are not valid XML.
        raw_tags = Counter(
            x.decode("ascii", "ignore").lower()
            for x in re.findall(rb"<\s*/?\s*([A-Za-z_][A-Za-z0-9_.:-]*)", data)
        )
        relevant = {k: raw_tags[k] for k in TARGETS if raw_tags[k]}
        for k, v in raw_tags.items():
            global_tags[k] += v

        if not relevant:
            continue

        try:
            node, method = parse_xml(data)
        except Exception as e:
            errors.append({
                "file": rel,
                "root": root.name,
                "size": len(data),
                "error": str(e)[:200],
                "header_hex": data[:32].hex()
            })
            file_results.append({
                "root": root.name,
                "file": rel,
                "size": len(data),
                "sha256": digest,
                "raw_target_tags": relevant,
                "parsed": False
            })
            continue

        samples = defaultdict(list)
        counts = Counter()
        stack = [(node, [])]

        while stack:
            el, ancestors = stack.pop()
            tag = tagname(el.tag)
            counts[tag] += 1

            if tag in TARGETS and len(samples[tag]) < 12:
                samples[tag].append({
                    "ancestors": ancestors[-5:],
                    **describe(el)
                })

            next_ancestors = ancestors + [tag]
            for child in reversed(list(el)):
                stack.append((child, next_ancestors))

        result = {
            "root": root.name,
            "file": rel,
            "size": len(data),
            "sha256": digest,
            "parse_method": method,
            "parsed": True,
            "root_tag": tagname(node.tag),
            "target_counts": {
                k: counts[k] for k in TARGETS if counts[k]
            },
            "samples": dict(samples)
        }
        file_results.append(result)

        for tag in relevant:
            target_files[tag].append({
                "root": root.name,
                "file": rel,
                "size": len(data),
                "count": relevant[tag]
            })

    except Exception as e:
        errors.append({"file": str(path), "error": str(e)[:200]})

summary = {
    "xml_files_examined": len(files),
    "files_with_target_tags": len(file_results),
    "files_with_parse_errors": len(errors),
    "global_target_tag_counts": {
        k: global_tags[k] for k in sorted(TARGETS)
    },
    "files_per_target_tag": {
        k: len(v) for k, v in target_files.items()
    },
    "createplayer_parts_files": createplayer
}

(OUT/"CHARACTER_SCHEMA_SUMMARY.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
)
(OUT/"CHARACTER_SCHEMA_DETAILS.json").write_text(
    json.dumps(file_results, ensure_ascii=False, indent=2), encoding="utf-8"
)
(OUT/"CHARACTER_SCHEMA_ERRORS.json").write_text(
    json.dumps(errors, ensure_ascii=False, indent=2), encoding="utf-8"
)
(OUT/"CREATEPLAYER_PARTS_IDENTITY.json").write_text(
    json.dumps(createplayer, ensure_ascii=False, indent=2), encoding="utf-8"
)

with open(OUT/"TARGET_TAG_FILES.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["tag", "root", "file", "size", "raw_occurrences"])
    for tag, entries in sorted(target_files.items()):
        for e in entries:
            w.writerow([tag, e["root"], e["file"], e["size"], e["count"]])

print("===== DEEP PASS 21 SUMMARY =====")
print(json.dumps(summary, ensure_ascii=False, indent=2))

print("\n===== FILES WITH CHARACTER STRUCTURES =====")
for r in file_results:
    if r.get("parsed"):
        print(r["root"], r["file"], r["root_tag"], r["target_counts"])

print("\n===== CREATEPLAYER PARTS =====")
for x in createplayer:
    print(x)

print("\n===== ERRORS =====")
print("Count:", len(errors))
for e in errors[:15]:
    print(e)

print("\n===== OUTPUT =====")
print(OUT)
