import os, re, json, collections, hashlib
import xml.etree.ElementTree as ET

BASE = os.path.expanduser(
    "~/storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
)
ROOT = os.path.join(BASE, "extracted_refpack_xml")
OUT = os.path.join(BASE, "reports/deep_pass_14")
os.makedirs(OUT, exist_ok=True)

def tag(x):
    return x.split("}")[-1] if "}" in x else x

def txt(node, name):
    for c in node:
        if tag(c.tag) == name:
            return (c.text or "").strip()
    return ""

all_xml = []
ai_profiles = []
parse_errors = []
filename_groups = collections.Counter()
root_counts = collections.Counter()
profile_details = []

for folder, _, files in os.walk(ROOT):
    for fn in files:
        if not fn.lower().endswith(".xml"):
            continue
        path = os.path.join(folder, fn)
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        try:
            raw = open(path, "rb").read()
            root = ET.fromstring(raw)
            rt = tag(root.tag)
            root_counts[rt] += 1
            all_xml.append(rel)

            if rt == "artficial_intelligence":
                stem = os.path.splitext(fn)[0]
                stages = {}
                refs = set()
                behaviors = []
                for n in root.iter():
                    nt = tag(n.tag)
                    if re.fullmatch(r"stage\d{2}", nt):
                        v = (n.text or "").strip()
                        if v:
                            stages[nt] = v
                            if re.fullmatch(r"trig\d+", v):
                                refs.add(v)
                    if nt == "behavior":
                        behaviors.append({
                            "text": (n.text or "").strip(),
                            "children": [tag(c.tag) for c in n]
                        })

                filename_groups[
                    "cha_digits" if re.fullmatch(r"cha\d+", stem.lower())
                    else "other_name"
                ] += 1

                item = {
                    "file": rel,
                    "filename": fn,
                    "stages": len(stages),
                    "trigger_refs": sorted(refs),
                    "behavior_nodes": len(behaviors),
                    "behavior_examples": behaviors[:3],
                    "sha256": hashlib.sha256(raw).hexdigest()
                }
                ai_profiles.append(item)
                profile_details.append(item)

        except Exception as e:
            parse_errors.append({"file": rel, "error": str(e)})

# Load Deep Pass 13 definitions and map.
p13 = os.path.join(BASE, "reports/deep_pass_13")
def load(name):
    with open(os.path.join(p13, name), encoding="utf-8") as f:
        return json.load(f)

definitions = load("AI_TRIGGER_RULES.json")
mapping = load("AI_BEHAVIOR_MAP.json")

unique_rules = []
for tid, item in definitions.items():
    for r in item["rules"]:
        unique_rules.append({
            "trigger": tid,
            "index": r["index"],
            "test": r.get("test", ""),
            "param": r.get("param", ""),
            "variety": r.get("variety", ""),
            "behavior": r.get("behavior", ""),
            "tendency": r.get("tendency", "")
        })

unique_behavior = collections.Counter(
    r["behavior"] for r in unique_rules if r["behavior"]
)
unique_tests = collections.Counter(
    r["test"] for r in unique_rules if r["test"]
)

# Repeated stage/profile assignments, counted separately.
mapped_behavior = collections.Counter()
mapped_test = collections.Counter()
for item in mapping:
    for r in item["rules"]:
        if r.get("behavior"):
            mapped_behavior[r["behavior"]] += 1
        if r.get("test"):
            mapped_test[r["test"]] += 1

summary = {
    "all_xml_files": len(all_xml),
    "xml_root_counts": dict(root_counts.most_common()),
    "ai_profiles_all_names": len(ai_profiles),
    "ai_profile_filename_groups": dict(filename_groups),
    "profiles_with_28_stages": sum(x["stages"] == 28 for x in ai_profiles),
    "profiles_with_other_stage_count": [
        {"file": x["file"], "stages": x["stages"]}
        for x in ai_profiles if x["stages"] != 28
    ],
    "ai_profile_behavior_nodes": sum(x["behavior_nodes"] for x in ai_profiles),
    "ai_profiles_with_behavior_nodes": [
        x["file"] for x in ai_profiles if x["behavior_nodes"]
    ],
    "unique_trigger_files": len(definitions),
    "unique_trigger_rules": len(unique_rules),
    "unique_behavior_rule_counts": dict(unique_behavior.most_common()),
    "unique_condition_test_counts": dict(unique_tests.most_common()),
    "mapped_behavior_counts_with_repetition": dict(mapped_behavior.most_common()),
    "mapped_condition_counts_with_repetition": dict(mapped_test.most_common()),
    "profile_xml_parse_errors": len(parse_errors)
}

def save(name, data):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

save("AI_RECONCILIATION_SUMMARY.json", summary)
save("ALL_AI_PROFILE_FILES.json", profile_details)
save("AI_UNIQUE_TRIGGER_RULES.json", unique_rules)
save("AI_RECONCILIATION_ERRORS.json", parse_errors)

print("===== DEEP PASS 14 SUMMARY =====")
print(json.dumps(summary, ensure_ascii=False, indent=2))
print("\n===== PROFILE FILES NOT NAMED cha + DIGITS =====")
for x in ai_profiles:
    if not re.fullmatch(r"cha\d+", os.path.splitext(x["filename"])[0].lower()):
        print(x["file"], "stages=", x["stages"],
              "refs=", len(x["trigger_refs"]))
print("\n===== AI PROFILES WITH BEHAVIOR NODES =====")
for x in ai_profiles:
    if x["behavior_nodes"]:
        print(x["file"], x["behavior_examples"])
print("\n===== OUTPUT =====")
print(OUT)
