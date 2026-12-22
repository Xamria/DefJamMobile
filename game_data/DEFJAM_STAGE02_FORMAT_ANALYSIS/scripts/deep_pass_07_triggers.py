import json, re, csv, time
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
DATA = BASE / "reports/deep_pass_05/STRUCTURED_GAME_DATA.jsonl"
ROOT = BASE / "extracted_big_containers"
DECODED = BASE / "extracted_refpack_xml"
OUT = BASE / "reports/deep_pass_07"
OUT.mkdir(parents=True, exist_ok=True)

TRIG = re.compile(r"trig\d{4}", re.I)
STAGE = re.compile(r"stage\d{2}", re.I)

references = defaultdict(list)
behavior_refs = defaultdict(list)
stage_counts = Counter()
profile_files = defaultdict(set)
behavior_fields = Counter()
behavior_values = defaultdict(Counter)
xml_file_ids = defaultdict(Counter)
binary_file_ids = defaultdict(Counter)
binary_offsets = defaultdict(list)

def collect_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for x in value:
            yield from collect_strings(x)
    elif isinstance(value, dict):
        for x in value.values():
            yield from collect_strings(x)

def add_ids(target, text, info):
    for match in TRIG.finditer(text):
        target[match.group(0).lower()].append(info)

start = time.time()
records = 0
trigger_lists = 0
behaviors = 0
ai_profiles = 0

with DATA.open(encoding="utf-8") as f:
    for line in f:
        try:
            r = json.loads(line)
        except Exception:
            continue

        records += 1
        tag = r.get("tag", "")
        file = r.get("file", "")
        children = r.get("children", {})

        if tag == "trigger_list":
            trigger_lists += 1
            for stage, value in children.items():
                if not STAGE.fullmatch(stage):
                    continue
                vals = value if isinstance(value, list) else [value]
                for val in vals:
                    for trig in TRIG.findall(str(val)):
                        trig = trig.lower()
                        stage_counts[stage] += 1
                        references[trig].append({
                            "file": file,
                            "stage": stage,
                            "value": str(val)[:150]
                        })
                        profile_files[trig].add(file)

        elif tag == "behavior":
            behaviors += 1
            for field, value in children.items():
                behavior_fields[field] += 1
                for s in collect_strings(value):
                    add_ids(behavior_refs, s, {
                        "file": file,
                        "field": field,
                        "text": s[:150]
                    })
                    if len(s) < 100:
                        behavior_values[field][s] += 1

        elif tag == "artficial_intelligence":
            ai_profiles += 1

# Scan decoded XML files separately.
decoded_files = sorted(p for p in DECODED.rglob("*") if p.is_file())
for i, p in enumerate(decoded_files, 1):
    try:
        data = p.read_bytes()
        text = data.decode("latin-1")
        for trig in TRIG.findall(text):
            xml_file_ids[trig.lower()][str(p.relative_to(DECODED))] += 1
    except Exception:
        pass
    if i % 200 == 0:
        print(f"Decoded XML scanned: {i}/{len(decoded_files)}")

# Stream through extracted binary assets. Do not load whole large files.
files = sorted(p for p in ROOT.rglob("*") if p.is_file())
chunk_size = 4 * 1024 * 1024
overlap = 64

for i, p in enumerate(files, 1):
    try:
        file_key = str(p.relative_to(ROOT))
        counts = Counter()
        offsets = defaultdict(list)
        carry = b""
        absolute = 0

        with p.open("rb") as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break

                block = carry + chunk
                base_offset = absolute - len(carry)

                for m in TRIG.finditer(block):
                    trig = m.group(0).decode("ascii").lower()
                    # Ignore matches entirely inside the previous overlap.
                    if m.end() <= len(carry):
                        continue
                    counts[trig] += 1
                    if len(offsets[trig]) < 5:
                        offsets[trig].append(base_offset + m.start())

                absolute += len(chunk)
                carry = block[-overlap:]

        for trig, count in counts.items():
            binary_file_ids[trig][file_key] += count
            binary_offsets[trig].extend(
                {"file": file_key, "offset": x}
                for x in offsets[trig]
            )

    except Exception:
        pass

    if i % 2000 == 0:
        print(f"Binary files scanned: {i}/{len(files)}")

all_ids = sorted(
    set(references) |
    set(behavior_refs) |
    set(xml_file_ids) |
    set(binary_file_ids)
)

summary = {
    "structured_records": records,
    "trigger_list_records": trigger_lists,
    "behavior_records": behaviors,
    "ai_profile_records": ai_profiles,
    "unique_trigger_ids": len(all_ids),
    "trigger_ids_in_stage_tables": len(references),
    "trigger_ids_in_behavior_records": len(behavior_refs),
    "trigger_ids_in_decoded_xml": len(xml_file_ids),
    "trigger_ids_in_binary_assets": len(binary_file_ids),
    "decoded_xml_files_scanned": len(decoded_files),
    "binary_files_scanned": len(files),
    "stage_field_reference_counts": dict(stage_counts),
    "elapsed_seconds": round(time.time() - start, 2),
}

(OUT / "DEEP_PASS_07_SUMMARY.json").write_text(
    json.dumps(summary, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

with (OUT / "TRIGGER_REFERENCE_MAP.csv").open(
    "w", encoding="utf-8", newline=""
) as f:
    w = csv.writer(f)
    w.writerow([
        "trigger_id", "stage_reference_count",
        "profile_files", "behavior_reference_count",
        "decoded_xml_file_count", "binary_file_count",
        "binary_occurrences"
    ])
    for trig in all_ids:
        w.writerow([
            trig,
            len(references[trig]),
            len(profile_files[trig]),
            len(behavior_refs[trig]),
            len(xml_file_ids[trig]),
            len(binary_file_ids[trig]),
            sum(binary_file_ids[trig].values())
        ])

details = {}
for trig in all_ids:
    details[trig] = {
        "stage_references": references[trig],
        "behavior_references": behavior_refs[trig][:100],
        "decoded_xml_files": dict(xml_file_ids[trig]),
        "binary_files": dict(binary_file_ids[trig]),
        "binary_sample_offsets": binary_offsets[trig][:100],
    }

(OUT / "TRIGGER_REFERENCE_DETAILS.json").write_text(
    json.dumps(details, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

(OUT / "BEHAVIOR_FIELD_COUNTS.json").write_text(
    json.dumps({
        "field_counts": behavior_fields.most_common(),
        "common_values": {
            k: v.most_common(30)
            for k, v in behavior_values.items()
        }
    }, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\n===== DEEP PASS 07 =====")
print(json.dumps(summary, indent=2, ensure_ascii=False))
print("\nMost referenced trigger IDs:")
ranked = sorted(
    all_ids,
    key=lambda x: len(references[x]),
    reverse=True
)
for trig in ranked[:30]:
    print(
        trig,
        "stage_refs=", len(references[trig]),
        "behavior_refs=", len(behavior_refs[trig]),
        "xml_files=", len(xml_file_ids[trig]),
        "binary_files=", len(binary_file_ids[trig]),
        "binary_hits=", sum(binary_file_ids[trig].values())
    )

print("\nReports:", OUT)
