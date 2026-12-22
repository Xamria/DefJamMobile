import json, re, csv
from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as ET

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
OUT = BASE / "reports/deep_pass_20"
OUT.mkdir(parents=True, exist_ok=True)

roots = [
    BASE / "extracted_refpack_xml",
    BASE / "extracted_big_containers"
]

name_re = re.compile(r"game.?data|fighter|character|char|roster|player|profile|select", re.I)
word_re = re.compile(rb"gamedata|fighter|character|roster|player|profile", re.I)

files = []
xml_roots = Counter()
xml_tags = Counter()
errors = []
keyword_hits = []
path_hits = []

for root in roots:
    if not root.exists():
        continue

    for p in root.rglob("*"):
        if not p.is_file():
            continue

        rel = str(p.relative_to(root))
        if name_re.search(rel):
            path_hits.append({
                "root":root.name,
                "file":rel,
                "size":p.stat().st_size
            })

        if p.suffix.lower() != ".xml":
            continue

        try:
            data = p.read_bytes()
            hits = [m.group().decode("ascii","ignore")
                    for m in word_re.finditer(data)]
            if hits:
                keyword_hits.append({
                    "root":root.name,
                    "file":rel,
                    "size":len(data),
                    "keywords":dict(Counter(x.lower() for x in hits))
                })

            cleaned = re.sub(rb"^\s*<\?xml[^>]*\?>",b"",data,count=1)
            try:
                node = ET.fromstring(cleaned)
            except Exception:
                node = ET.fromstring(b"<wrapper>"+cleaned+b"</wrapper>")

            xml_roots[node.tag.rsplit("}",1)[-1]] += 1
            for el in node.iter():
                xml_tags[el.tag.rsplit("}",1)[-1]] += 1

        except Exception as e:
            errors.append({
                "root":root.name,
                "file":rel,
                "size":p.stat().st_size,
                "error":str(e)[:200],
                "header":p.read_bytes()[:32].hex() if p.stat().st_size else ""
            })

summary = {
    "path_candidates":len(path_hits),
    "keyword_files":len(keyword_hits),
    "xml_root_counts":dict(xml_roots.most_common()),
    "top_xml_tags":dict(xml_tags.most_common(150)),
    "xml_errors":len(errors)
}

for name,obj in [
    ("SUMMARY.json",summary),
    ("PATH_CANDIDATES.json",path_hits),
    ("KEYWORD_HITS.json",keyword_hits),
    ("XML_ERRORS.json",errors)
]:
    (OUT/name).write_text(
        json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8"
    )

with open(OUT/"PATH_CANDIDATES.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["root","file","size"])
    for x in path_hits:
        w.writerow([x["root"],x["file"],x["size"]])

print("===== DEEP PASS 20 SUMMARY =====")
print(json.dumps(summary,ensure_ascii=False,indent=2))

print("\n===== PATH CANDIDATES =====")
for x in path_hits[:200]:
    print(x["root"],x["file"],x["size"])

print("\n===== KEYWORD FILES =====")
for x in keyword_hits[:100]:
    print(x["root"],x["file"],x["keywords"])

print("\n===== OUTPUT =====")
print(OUT)
