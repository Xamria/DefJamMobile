import json, re, csv, hashlib
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
XML = BASE / "extracted_refpack_xml"
OUT = BASE / "reports/deep_pass_17"
OUT.mkdir(parents=True, exist_ok=True)

AI_DIR = Path("ASSETS/AI/AI.VIV.contents/assets/ai")

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def parse_multi_root(data):
    data = re.sub(
        br'^\s*<\?xml[^>]*\?>',
        b'',
        data,
        count=1,
        flags=re.I
    )
    return ET.fromstring(b"<_wrapper>" + data + b"</_wrapper>")

def text_of(node):
    return (node.text or "").strip() if node is not None else ""

profiles = []
errors = []
hash_groups = defaultdict(list)
trigger_counts = Counter()
tendency_counts = Counter()
stage_counts = Counter()
root_counts = Counter()

files = sorted(
    p for p in (XML / AI_DIR).glob("*.xml")
    if re.fullmatch(r"(?:cha|char)\d+\.xml", p.name)
)

for path in files:
    try:
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        wrapper = parse_multi_root(raw)

        ai = wrapper.find("artficial_intelligence")
        if ai is None:
            raise ValueError("artficial_intelligence root not found")

        stages = {}
        trigger_list = ai.find("trigger_list")
        if trigger_list is not None:
            for node in trigger_list:
                if re.fullmatch(r"stage\d{2}", node.tag):
                    stages[node.tag] = text_of(node)

        tendencies = {}
        tendency_list = ai.find("tendency_list")
        if tendency_list is not None:
            for difficulty in tendency_list:
                tendencies[difficulty.tag] = {
                    item.tag: text_of(item)
                    for item in difficulty
                }

        record = {
            "profile": path.stem,
            "file": str(path.relative_to(XML)),
            "sha256": digest,
            "size": len(raw),
            "stage_count": len(stages),
            "stages": stages,
            "trigger_refs": sorted(set(stages.values())),
            "tendencies": tendencies,
        }

        profiles.append(record)
        hash_groups[digest].append(path.name)

        for stage, trigger in stages.items():
            stage_counts[stage] += 1
            trigger_counts[trigger] += 1

        for difficulty, values in tendencies.items():
            for key, value in values.items():
                tendency_counts[(difficulty, key, value)] += 1

    except Exception as e:
        errors.append({
            "file": str(path.relative_to(XML)),
            "error": str(e)
        })

duplicates = [
    names for names in hash_groups.values()
    if len(names) > 1
]

# Сверка с картой предыдущего прохода
old_path = BASE / "reports/deep_pass_15/FULL_AI_PROFILES_194.json"
old_comparison = {
    "available": old_path.exists(),
    "matched_profiles": 0,
    "stage_mismatches": [],
    "missing_profiles": []
}

if old_path.exists():
    old = json.loads(old_path.read_text(encoding="utf-8"))
    old_by_name = {x["profile"]: x for x in old}
    new_by_name = {x["profile"]: x for x in profiles}

    for name, current in new_by_name.items():
        previous = old_by_name.get(name)
        if previous is None:
            old_comparison["missing_profiles"].append(name)
            continue

        old_comparison["matched_profiles"] += 1
        if current["stages"] != previous.get("stages", {}):
            old_comparison["stage_mismatches"].append(name)

    for name in old_by_name:
        if name not in new_by_name:
            old_comparison["missing_profiles"].append(name)

summary = {
    "profiles_found": len(files),
    "profiles_parsed": len(profiles),
    "profile_errors": len(errors),
    "profiles_with_28_stages": sum(
        p["stage_count"] == 28 for p in profiles
    ),
    "incomplete_profiles": [
        {"profile": p["profile"], "stage_count": p["stage_count"]}
        for p in profiles if p["stage_count"] != 28
    ],
    "total_stage_assignments": sum(p["stage_count"] for p in profiles),
    "unique_triggers": len(trigger_counts),
    "trigger_usage_counts": dict(trigger_counts),
    "unique_profile_hashes": len(hash_groups),
    "duplicate_hash_groups": duplicates,
    "old_map_comparison": old_comparison,
    "difficulty_sections": dict(Counter(
        difficulty
        for p in profiles
        for difficulty in p["tendencies"]
    )),
    "tendency_value_combinations": len(tendency_counts),
}

(OUT / "NORMALIZED_AI_PROFILES.json").write_text(
    json.dumps(profiles, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
(OUT / "AI_NORMALIZATION_ERRORS.json").write_text(
    json.dumps(errors, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
(OUT / "DEEP_PASS_17_SUMMARY.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

with open(OUT / "AI_PROFILE_STAGE_MAP.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["profile", "stage", "trigger"])
    for p in profiles:
        for stage, trigger in sorted(p["stages"].items()):
            w.writerow([p["profile"], stage, trigger])

with open(OUT / "AI_TENDENCIES.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["profile", "difficulty", "field", "value"])
    for p in profiles:
        for difficulty, values in p["tendencies"].items():
            for key, value in values.items():
                w.writerow([p["profile"], difficulty, key, value])

report = [
    "# Deep Pass 17 — AI normalization",
    "",
    f"- Profiles found: {len(files)}",
    f"- Profiles parsed: {len(profiles)}",
    f"- Parsing errors: {len(errors)}",
    f"- Profiles with 28 stages: {summary['profiles_with_28_stages']}",
    f"- Stage assignments: {summary['total_stage_assignments']}",
    f"- Unique triggers: {summary['unique_triggers']}",
    f"- Duplicate hash groups: {len(duplicates)}",
    "",
    "## Previous map comparison",
    json.dumps(old_comparison, ensure_ascii=False, indent=2),
    "",
    "## Duplicate groups",
    json.dumps(duplicates, ensure_ascii=False, indent=2),
    "",
    "## Errors",
    json.dumps(errors, ensure_ascii=False, indent=2),
]
(OUT / "DEEP_PASS_17_REPORT.md").write_text(
    "\n".join(report), encoding="utf-8"
)

print("===== DEEP PASS 17 SUMMARY =====")
print(json.dumps(summary, ensure_ascii=False, indent=2))
print("\n===== OUTPUT =====")
print(OUT)
