import os, re, json, hashlib, collections
import xml.etree.ElementTree as ET

BASE = os.path.expanduser(
    "~/storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
)
ROOT = os.path.join(BASE, "extracted_refpack_xml")
OUT = os.path.join(BASE, "reports/deep_pass_13")
os.makedirs(OUT, exist_ok=True)

def local(tag):
    return tag.split("}")[-1] if "}" in tag else tag

def parse_file(path):
    raw = open(path, "rb").read()
    try:
        return ET.fromstring(raw), None
    except Exception as e:
        return None, str(e)

def child_text(node, name):
    for c in node:
        if local(c.tag) == name:
            return (c.text or "").strip()
    return ""

profiles = {}
trigger_rules = {}
trigger_errors = []
profile_errors = []

for folder, _, files in os.walk(ROOT):
    for fn in files:
        if not fn.lower().endswith(".xml"):
            continue
        path = os.path.join(folder, fn)
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        stem = os.path.splitext(fn)[0].lower()

        if re.fullmatch(r"cha\d+", stem):
            root, err = parse_file(path)
            if root is None:
                profile_errors.append({"file": rel, "error": err})
                continue

            stages = {}
            refs = set()
            for node in root.iter():
                tag = local(node.tag)
                if re.fullmatch(r"stage\d{2}", tag):
                    value = (node.text or "").strip()
                    if value:
                        stages[tag] = value
                        if re.fullmatch(r"trig\d+", value):
                            refs.add(value)

            profiles[stem] = {
                "file": rel,
                "stages": stages,
                "trigger_refs": sorted(refs)
            }

        elif re.fullmatch(r"trig\d+", stem):
            raw = open(path, "rb").read()
            root, err = parse_file(path)
            rules = []

            if root is not None:
                nodes = [n for n in root.iter() if local(n.tag) == "trigger"]
                for i, node in enumerate(nodes):
                    rule = {
                        "index": i,
                        "test": child_text(node, "test"),
                        "param": child_text(node, "param"),
                        "variety": child_text(node, "variety"),
                        "behavior": child_text(node, "behavior"),
                        "tendency": child_text(node, "tendency"),
                        "children": [local(c.tag) for c in node]
                    }
                    if any(rule[k] for k in
                           ("test", "param", "variety", "behavior", "tendency")):
                        rules.append(rule)
            else:
                # Recovery: parse individual trigger fragments in malformed files.
                text = raw.decode("utf-8", errors="replace")
                fragments = re.findall(
                    r"<trigger(?:\s[^>]*)?>.*?</trigger>",
                    text, flags=re.I | re.S
                )
                for i, fragment in enumerate(fragments):
                    try:
                        node = ET.fromstring(fragment)
                        rules.append({
                            "index": i,
                            "test": child_text(node, "test"),
                            "param": child_text(node, "param"),
                            "variety": child_text(node, "variety"),
                            "behavior": child_text(node, "behavior"),
                            "tendency": child_text(node, "tendency"),
                            "children": [local(c.tag) for c in node],
                            "recovered_fragment": True
                        })
                    except Exception:
                        pass

            trigger_rules[stem] = {
                "file": rel,
                "rules": rules,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "parse_error": err
            }
            if err:
                trigger_errors.append({
                    "id": stem, "file": rel, "error": err,
                    "recovered_rules": len(rules)
                })

# Build profile -> stage -> trigger -> rules map.
mapping = []
stage_counts = collections.Counter()
trigger_usage = collections.Counter()
behavior_counts = collections.Counter()
test_counts = collections.Counter()
param_counts = collections.Counter()
tendency_counts = collections.Counter()
missing = set()

for profile_id, profile in sorted(profiles.items()):
    for stage, trigger_id in sorted(profile["stages"].items()):
        if not re.fullmatch(r"trig\d+", trigger_id):
            continue

        stage_counts[stage] += 1
        trigger_usage[trigger_id] += 1
        definition = trigger_rules.get(trigger_id)

        if definition is None:
            missing.add(trigger_id)
            rules = []
        else:
            rules = definition["rules"]

        for rule in rules:
            if rule["behavior"]:
                behavior_counts[rule["behavior"]] += 1
            if rule["test"]:
                test_counts[rule["test"]] += 1
            if rule["param"]:
                param_counts[rule["test"] + "|" + rule["param"]] += 1
            if rule["tendency"]:
                tendency_counts[rule["tendency"]] += 1

        mapping.append({
            "profile": profile_id,
            "stage": stage,
            "trigger": trigger_id,
            "trigger_file": definition["file"] if definition else None,
            "rules": rules
        })

all_profile_refs = {
    trigger for p in profiles.values() for trigger in p["trigger_refs"]
}
all_definition_ids = set(trigger_rules)

summary = {
    "profiles_found": len(profiles),
    "trigger_files_found": len(trigger_rules),
    "profile_trigger_references": len(all_profile_refs),
    "trigger_ids_with_definition_files": len(all_profile_refs & all_definition_ids),
    "profile_trigger_ids_missing_files": sorted(all_profile_refs - all_definition_ids),
    "definition_files_not_referenced": sorted(all_definition_ids - all_profile_refs),
    "stage_assignments": len(mapping),
    "stage_fields": dict(sorted(stage_counts.items())),
    "rules_in_trigger_files": sum(len(x["rules"]) for x in trigger_rules.values()),
    "behavior_rule_counts": dict(behavior_counts.most_common()),
    "condition_test_counts": dict(test_counts.most_common()),
    "condition_parameter_counts": dict(param_counts.most_common(100)),
    "tendency_counts": dict(tendency_counts.most_common()),
    "trigger_parse_errors": len(trigger_errors),
    "profile_parse_errors": len(profile_errors)
}

def save(name, data):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

save("AI_BEHAVIOR_MAP.json", mapping)
save("AI_PROFILE_TRIGGER_MAP.json", profiles)
save("AI_TRIGGER_RULES.json", trigger_rules)
save("AI_BEHAVIOR_SUMMARY.json", summary)
save("AI_TRIGGER_PARSE_ERRORS.json", trigger_errors)
save("AI_PROFILE_PARSE_ERRORS.json", profile_errors)

with open(os.path.join(OUT, "AI_BEHAVIOR_MAP.csv"), "w", encoding="utf-8") as f:
    import csv
    w = csv.writer(f)
    w.writerow(["profile", "stage", "trigger", "rule_index",
                "test", "param", "variety", "behavior", "tendency"])
    for item in mapping:
        for rule in item["rules"]:
            w.writerow([
                item["profile"], item["stage"], item["trigger"],
                rule["index"], rule["test"], rule["param"],
                rule["variety"], rule["behavior"], rule["tendency"]
            ])

print("===== DEEP PASS 13 SUMMARY =====")
print(json.dumps(summary, ensure_ascii=False, indent=2))
print("\n===== SAMPLE PROFILE MAPPING =====")
for item in mapping[:12]:
    print(item["profile"], item["stage"], item["trigger"],
          "rules=", len(item["rules"]))
    for rule in item["rules"][:2]:
        print("   ", rule)
print("\n===== OUTPUT =====")
print(OUT)
