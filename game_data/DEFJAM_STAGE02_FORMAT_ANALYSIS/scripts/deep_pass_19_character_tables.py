import re, json, csv, hashlib
from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as ET

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
OUT = BASE / "reports/deep_pass_19"
OUT.mkdir(parents=True, exist_ok=True)

roots = [
    BASE / "extracted_refpack_xml",
    BASE / "extracted_big_containers"
]

patterns = {
    "cha_id": re.compile(rb"(?i)\bcha\d{4,6}\b"),
    "char_id": re.compile(rb"(?i)\bchar\d{4,6}\b"),
    "fighter": re.compile(rb"(?i)fighter"),
    "character": re.compile(rb"(?i)character"),
    "profile": re.compile(rb"(?i)profile"),
    "ai": re.compile(rb"(?i)(?:^|[^a-z])ai(?:[^a-z]|$)"),
    "gamedata": re.compile(rb"(?i)gamedata"),
}

xml_files = []
errors = []
keyword_files = []
root_counts = Counter()
tag_counts = Counter()
attribute_counts = Counter()
value_samples = {}
file_ext_counts = Counter()
total_bytes = 0

def local(tag):
    return tag.rsplit("}", 1)[-1].lower()

for root in roots:
    if not root.exists():
        continue

    for p in root.rglob("*.xml"):
        if p.is_file():
            xml_files.append((root, p))

for root, path in xml_files:
    try:
        data = path.read_bytes()
        total_bytes += len(data)
        ext = path.suffix.lower()
        file_ext_counts[ext] += 1

        found = {}
        for key, pat in patterns.items():
            matches = pat.findall(data)
            if matches:
                found[key] = Counter(
                    x.decode("ascii", "ignore").lower() for x in matches
                )

        if found:
            contexts = {}
            for key, pat in patterns.items():
                if key not in found:
                    continue
                contexts[key] = []
                for m in list(pat.finditer(data))[:12]:
                    a, b = max(0, m.start()-90), min(len(data),m.end()+120)
                    contexts[key].append(
                        data[a:b].decode("utf-8","replace")
                        .replace("\x00"," ")
                        .replace("\n"," ")[:260]
                    )

            keyword_files.append({
                "root": root.name,
                "file": str(path.relative_to(root)),
                "size": len(data),
                "matches": {k:dict(v) for k,v in found.items()},
                "contexts": contexts
            })

        # XML may contain proprietary comments / multiple top-level elements.
        cleaned = re.sub(rb"^\s*<\?xml[^>]*\?>", b"", data, count=1)
        try:
            node = ET.fromstring(cleaned)
        except Exception:
            try:
                node = ET.fromstring(b"<_wrapper>" + cleaned + b"</_wrapper>")
            except Exception as e:
                errors.append({
                    "file":str(path.relative_to(root)),
                    "error":str(e)[:250]
                })
                continue

        root_counts[local(node.tag)] += 1

        for el in node.iter():
            tag_counts[local(el.tag)] += 1
            for k,v in el.attrib.items():
                attribute_counts[local(k)] += 1
                if len(value_samples.setdefault(local(k), [])) < 30:
                    value_samples[local(k)].append(str(v)[:160])

    except Exception as e:
        errors.append({"file":str(path),"error":str(e)[:250]})

summary = {
    "xml_files_found":len(xml_files),
    "xml_bytes_scanned":total_bytes,
    "xml_parse_errors":len(errors),
    "files_with_relevant_keywords":len(keyword_files),
    "root_tag_counts":dict(root_counts.most_common()),
    "top_element_tags":dict(tag_counts.most_common(100)),
    "top_attribute_names":dict(attribute_counts.most_common(100)),
    "attribute_value_samples":value_samples,
    "keyword_file_counts":dict(Counter(
        k for f in keyword_files for k in f["matches"]
    )),
    "errors_sample":errors[:100]
}

(OUT/"CHARACTER_TABLE_SUMMARY.json").write_text(
    json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8"
)
(OUT/"CHARACTER_TABLE_KEYWORD_HITS.json").write_text(
    json.dumps(keyword_files,ensure_ascii=False,indent=2),encoding="utf-8"
)
(OUT/"CHARACTER_TABLE_ERRORS.json").write_text(
    json.dumps(errors,ensure_ascii=False,indent=2),encoding="utf-8"
)

with open(OUT/"CHARACTER_TABLE_CANDIDATES.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["root","file","size","keyword_types","matched_values"])
    for rec in keyword_files:
        values = []
        for group in rec["matches"].values():
            values.extend(group.keys())
        w.writerow([
            rec["root"],rec["file"],rec["size"],
            ";".join(rec["matches"]),
            ";".join(sorted(set(values)))
        ])

print("===== DEEP PASS 19 SUMMARY =====")
print(json.dumps(summary,ensure_ascii=False,indent=2))
print("\n===== KEYWORD CANDIDATES =====")
for rec in keyword_files[:100]:
    print(rec["root"],rec["file"],rec["matches"])
print("\n===== OUTPUT =====")
print(OUT)
