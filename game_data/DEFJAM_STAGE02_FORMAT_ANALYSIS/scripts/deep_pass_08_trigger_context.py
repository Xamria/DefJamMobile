import json, re, csv, time
from pathlib import Path
from collections import Counter, defaultdict
from xml.etree import ElementTree as ET

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
DATA = BASE / "reports/deep_pass_05/STRUCTURED_GAME_DATA.jsonl"
XML = BASE / "extracted_refpack_xml"
OUT = BASE / "reports/deep_pass_08"
OUT.mkdir(parents=True, exist_ok=True)

PAT = re.compile(r"trig\d{4}", re.I)
TAG = re.compile(r"<\s*([A-Za-z_][A-Za-z0-9_.:-]*)\b")

stage_map = defaultdict(list)
stage_frequency = Counter()
xml_frequency = Counter()
xml_files = defaultdict(set)
contexts = defaultdict(list)
tag_contexts = defaultdict(Counter)
file_counts = Counter()

# 1. Recover exact profile -> stage -> trigger assignments.
with DATA.open(encoding="utf-8") as f:
    for line in f:
        try:
            r = json.loads(line)
        except Exception:
            continue

        if r.get("tag") != "trigger_list":
            continue

        profile = r.get("file", "")
        for stage, value in r.get("children", {}).items():
            if not re.fullmatch(r"stage\d{2}", stage, re.I):
                continue

            values = value if isinstance(value, list) else [value]
            for v in values:
                for trig in PAT.findall(str(v)):
                    trig = trig.lower()
                    stage_map[trig].append({
                        "profile": profile,
                        "stage": stage,
                        "value": str(v)
                    })
                    stage_frequency[(trig, stage)] += 1

# 2. Search every decoded XML and capture surrounding context.
files = sorted(p for p in XML.rglob("*") if p.is_file())
start = time.time()
total_hits = 0
files_with_hits = 0

for i, path in enumerate(files, 1):
    try:
        data = path.read_bytes()
        text = data.decode("latin-1")
        rel = str(path.relative_to(XML))
        matches = list(PAT.finditer(text))

        if matches:
            files_with_hits += 1

        for m in matches:
            trig = m.group(0).lower()
            total_hits += 1
            xml_frequency[trig] += 1
            xml_files[trig].add(rel)
            file_counts[rel] += 1

            start_pos = max(0, m.start() - 240)
            end_pos = min(len(text), m.end() + 240)
            snippet = text[start_pos:end_pos]

            nearby_tags = TAG.findall(snippet)
            for tag in nearby_tags:
                tag_contexts[trig][tag] += 1

            # Save only a few examples per trigger per file.
            if sum(1 for x in contexts[trig] if x["file"] == rel) < 3:
                contexts[trig].append({
                    "file": rel,
                    "offset": m.start(),
                    "snippet": snippet,
                    "nearby_tags": nearby_tags
                })

    except Exception:
        pass

    if i % 200 == 0:
        print(f"XML scanned: {i}/{len(files)}")

# 3. Build profile-stage matrix.
matrix = []
for trig, assignments in sorted(stage_map.items()):
    for a in assignments:
        matrix.append({
            "trigger_id": trig,
            "profile": a["profile"],
            "stage": a["stage"],
            "value": a["value"]
        })

with (OUT / "TRIGGER_STAGE_MATRIX.csv").open(
    "w", encoding="utf-8", newline=""
) as f:
    w = csv.DictWriter(
        f, fieldnames=["trigger_id", "profile", "stage", "value"]
    )
    w.writeheader()
    w.writerows(matrix)

# 4. Trigger overview.
all_ids = sorted(set(stage_map) | set(xml_frequency))

overview = []
for trig in all_ids:
    overview.append({
        "trigger_id": trig,
        "stage_assignments": len(stage_map[trig]),
        "xml_occurrences": xml_frequency[trig],
        "xml_file_count": len(xml_files[trig]),
        "stages": dict(Counter(
            a["stage"] for a in stage_map[trig]
        )),
        "common_nearby_tags": tag_contexts[trig].most_common(20),
        "xml_files": sorted(xml_files[trig])
    })

summary = {
    "trigger_ids_in_profiles": len(stage_map),
    "trigger_ids_in_xml": len(xml_frequency),
    "xml_files_scanned": len(files),
    "xml_files_with_trigger_ids": files_with_hits,
    "total_xml_occurrences": total_hits,
    "profile_stage_assignments": len(matrix),
    "top_trigger_ids": sorted(
        overview,
        key=lambda x: x["stage_assignments"],
        reverse=True
    )[:30],
    "most_common_xml_tags": {
        trig: tag_contexts[trig].most_common(15)
        for trig in sorted(all_ids)
    },
    "most_active_xml_files": file_counts.most_common(50),
    "elapsed_seconds": round(time.time() - start, 2)
}

(OUT / "DEEP_PASS_08_SUMMARY.json").write_text(
    json.dumps(summary, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

(OUT / "TRIGGER_XML_CONTEXTS.json").write_text(
    json.dumps(contexts, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

(OUT / "TRIGGER_XML_FILES.json").write_text(
    json.dumps({
        trig: sorted(paths)
        for trig, paths in xml_files.items()
    }, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\n===== DEEP PASS 08 =====")
print(json.dumps({
    k: v for k, v in summary.items()
    if k not in ("most_common_xml_tags", "top_trigger_ids")
}, indent=2, ensure_ascii=False))

print("\nTOP TRIGGERS:")
for x in summary["top_trigger_ids"]:
    print(
        x["trigger_id"],
        "profiles=", x["stage_assignments"],
        "XML occurrences=", x["xml_occurrences"],
        "XML files=", x["xml_file_count"],
        "tags=", x["common_nearby_tags"][:5]
    )

print("\nTOP XML FILES:")
for name, count in file_counts.most_common(25):
    print(count, name)

print("\nReports:", OUT)
