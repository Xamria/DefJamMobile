import os, re, json, csv, collections, hashlib
import xml.etree.ElementTree as ET

BASE = os.path.expanduser(
    "~/storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
)
ROOT = os.path.join(BASE, "extracted_refpack_xml")
OUT = os.path.join(BASE, "reports/deep_pass_15")
P13 = os.path.join(BASE, "reports/deep_pass_13")
os.makedirs(OUT, exist_ok=True)

def tag(x):
    return x.split("}")[-1] if "}" in x else x

def child_text(node, name):
    for c in node:
        if tag(c.tag) == name:
            return (c.text or "").strip()
    return ""

with open(os.path.join(P13, "AI_TRIGGER_RULES.json"), encoding="utf-8") as f:
    definitions = json.load(f)

profiles = []
errors = []
trigger_usage = collections.Counter()
behavior_usage = collections.Counter()
condition_usage = collections.Counter()
stage_usage = collections.Counter()
mapping = []
profile_name_groups = collections.Counter()
profile_hashes = collections.defaultdict(list)

for folder, _, files in os.walk(ROOT):
    for fn in files:
        if not fn.lower().endswith(".xml"):
            continue

        stem = os.path.splitext(fn)[0]
        if not re.fullmatch(r"(?:cha|char)\d+", stem.lower()):
            continue

        path = os.path.join(folder, fn)
        rel = os.path.relpath(path, ROOT).replace("\\", "/")

        try:
            raw = open(path, "rb").read()
            root = ET.fromstring(raw)
            if tag(root.tag) != "artficial_intelligence":
                continue

            stages = {}
            for node in root.iter():
                name = tag(node.tag)
                if re.fullmatch(r"stage\d{2}", name):
                    value = (node.text or "").strip()
                    if value:
                        stages[name] = value

            refs = sorted(set(
                v for v in stages.values()
                if re.fullmatch(r"trig\d+", v)
            ))

            profile_name_groups[
                "cha" if stem.lower().startswith("cha") else "char"
            ] += 1
            profile_hashes[hashlib.sha256(raw).hexdigest()].append(rel)

            profile = {
                "profile": stem,
                "file": rel,
                "filename_group": "cha" if stem.lower().startswith("cha") else "char",
                "sha256": hashlib.sha256(raw).hexdigest(),
                "stages": stages,
                "trigger_refs": refs
            }
            profiles.append(profile)

            for stage, trigger_id in sorted(stages.items()):
                if not re.fullmatch(r"trig\d+", trigger_id):
                    continue

                stage_usage[stage] += 1
                trigger_usage[trigger_id] += 1
                definition = definitions.get(trigger_id)
                rules = definition["rules"] if definition else []

                for rule in rules:
                    if rule.get("behavior"):
                        behavior_usage[rule["behavior"]] += 1
                    if rule.get("test"):
                        condition_usage[rule["test"]] += 1

                mapping.append({
                    "profile": stem,
                    "file": rel,
                    "stage": stage,
                    "trigger": trigger_id,
                    "rules": rules
                })

        except Exception as e:
            errors.append({"file": rel, "error": str(e)})

used_ids = set(trigger_usage)
defined_ids = set(definitions)

summary = {
    "profiles": len(profiles),
    "profile_filename_groups": dict(profile_name_groups),
    "profiles_with_28_stages": sum(len(p["stages"]) == 28 for p in profiles),
    "profiles_with_incomplete_stages": [
        {"profile": p["profile"], "stage_count": len(p["stages"])}
        for p in profiles if len(p["stages"]) != 28
    ],
    "stage_assignments": len(mapping),
    "stage_counts": dict(sorted(stage_usage.items())),
    "unique_trigger_ids_used": len(used_ids),
    "unique_trigger_ids_defined": len(defined_ids),
    "used_ids_without_definition": sorted(used_ids - defined_ids),
    "unused_definition_ids": sorted(defined_ids - used_ids),
    "trigger_usage_counts": dict(trigger_usage.most_common()),
    "unique_trigger_rules": sum(len(x["rules"]) for x in definitions.values()),
    "mapped_behavior_counts": dict(behavior_usage.most_common()),
    "mapped_condition_counts": dict(condition_usage.most_common()),
    "duplicate_profile_hash_groups": [
        paths for paths in profile_hashes.values() if len(paths) > 1
    ],
    "profile_errors": len(errors)
}

def save(name, data):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

save("FULL_AI_PROFILES_194.json", profiles)
save("FULL_AI_STAGE_TRIGGER_MAP.json", mapping)
save("FULL_AI_MAP_SUMMARY.json", summary)
save("FULL_AI_MAP_ERRORS.json", errors)

with open(os.path.join(OUT, "FULL_AI_STAGE_TRIGGER_MAP.csv"),
          "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "profile", "file", "stage", "trigger",
        "rule_index", "test", "param", "variety", "behavior", "tendency"
    ])
    for item in mapping:
        for rule in item["rules"]:
            w.writerow([
                item["profile"], item["file"], item["stage"],
                item["trigger"], rule.get("index"),
                rule.get("test"), rule.get("param"),
                rule.get("variety"), rule.get("behavior"),
                rule.get("tendency")
            ])

print("===== DEEP PASS 15 SUMMARY =====")
print(json.dumps(summary, ensure_ascii=False, indent=2))
print("\n===== PROFILE EXAMPLES =====")
for p in profiles[:8]:
    print(p["profile"], p["filename_group"],
          "stages=", len(p["stages"]),
          "triggers=", len(p["trigger_refs"]))
print("\n===== OUTPUT =====")
print(OUT)
