import os, re, json, csv, hashlib, collections, xml.etree.ElementTree as ET
from pathlib import Path

BASE = Path(os.environ.get("BASE", str(Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS")))
SRC = BASE / "extracted_refpack_xml"
OUT = BASE / "reports/deep_pass_11"
OUT.mkdir(parents=True, exist_ok=True)

def local(tag):
    return tag.split("}")[-1] if "}" in tag else tag

def read_xml(path):
    data = path.read_bytes()
    try:
        return ET.fromstring(data), "direct"
    except Exception:
        pass
    # Some files contain a comment/root before trigger_list or multiple XML roots.
    m = re.search(rb"<trigger_list\b.*?</trigger_list\s*>", data, re.S)
    if m:
        try:
            return ET.fromstring(m.group(0)), "trigger_fragment"
        except Exception:
            pass
    try:
        text = data.decode("utf-8", "replace")
        text = re.sub(r"<\?xml[^>]*\?>", "", text)
        text = re.sub(r"<\?[^>]*\?>", "", text)
        return ET.fromstring("<ROOT>" + text + "</ROOT>"), "wrapped"
    except Exception:
        return None, "failed"

def children_text(node):
    return {local(x.tag): (x.text or "").strip() for x in list(node)}

def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

trigger_files = sorted(SRC.rglob("trig[0-9][0-9][0-9][0-9].xml"))
rules, file_stats, errors = [], [], []
test_counts = collections.Counter()
behavior_counts = collections.Counter()
field_counts = collections.Counter()
param_values = collections.defaultdict(collections.Counter)
rule_hashes = collections.defaultdict(list)
behavior_contexts = collections.defaultdict(list)
parse_methods = collections.Counter()
all_xml = list(SRC.rglob("*.xml"))

for p in trigger_files:
    root, method = read_xml(p)
    parse_methods[method] += 1
    if root is None:
        errors.append({"file": str(p.relative_to(SRC)), "error": "unparseable"})
        continue

    nodes = [x for x in root.iter() if local(x.tag) == "trigger"]
    file_id = p.stem
    signatures = []
    for index, node in enumerate(nodes, 1):
        d = children_text(node)
        conditions = []
        for n in range(1, 5):
            test = d.get("test" if n == 1 else f"test{n}", "")
            param = d.get("param" if n == 1 else f"param{n}", "")
            if test:
                conditions.append({"slot": n, "test": test, "param": param})
                test_counts[test] += 1
                if param:
                    param_values[test][param] += 1
        behavior = d.get("behavior", "")
        if behavior:
            behavior_counts[behavior] += 1
        for k, v in d.items():
            field_counts[k] += 1

        record = {
            "file": file_id,
            "path": str(p.relative_to(SRC)),
            "index": index,
            "conditions": conditions,
            "variety": d.get("variety", ""),
            "behavior": behavior,
            "tendency": d.get("tendency", ""),
            "Attribute": d.get("Attribute", ""),
            "raw_fields": d
        }
        rules.append(record)
        signatures.append({
            "conditions": conditions,
            "variety": record["variety"],
            "behavior": behavior,
            "tendency": record["tendency"],
            "Attribute": record["Attribute"]
        })
        rule_hashes[sha(signatures[-1])].append(f"{file_id}#{index}")

    file_stats.append({
        "file": file_id,
        "path": str(p.relative_to(SRC)),
        "parse_method": method,
        "trigger_count": len(nodes),
        "unique_rule_count": len({sha(x) for x in signatures})
    })

# Inspect profile and other XML files for behavior definitions/context.
profile_records = 0
for p in all_xml:
    if p.name.startswith("trig"):
        continue
    root, method = read_xml(p)
    if root is None:
        continue
    for node in root.iter():
        if local(node.tag) == "behavior":
            value = (node.text or "").strip()
            if value:
                behavior_contexts[value].append({
                    "file": str(p.relative_to(SRC)),
                    "parent": local(node.getparent().tag) if hasattr(node, "getparent") else ""
                })
                profile_records += 1

# Profile IDs from previous stage matrix, when present.
matrix = OUT.parent / "deep_pass_08" / "TRIGGER_STAGE_MATRIX.csv"
profile_ids = set()
if matrix.exists():
    with matrix.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            for k, v in row.items():
                if v and re.fullmatch(r"trig\d{4}", v.strip()):
                    profile_ids.add(v.strip())

used_ids = {p.stem for p in trigger_files}
summary = {
    "trigger_files": len(trigger_files),
    "parsed_trigger_files": len(file_stats),
    "parse_methods": dict(parse_methods),
    "trigger_rules_extracted": len(rules),
    "unique_condition_tests": len(test_counts),
    "unique_behaviors": len(behavior_counts),
    "unique_profile_ids_from_matrix": len(profile_ids),
    "profile_ids_without_files": sorted(profile_ids - used_ids),
    "trigger_files_not_in_matrix": sorted(used_ids - profile_ids) if profile_ids else [],
    "behavior_xml_occurrences": profile_records,
    "elapsed_scope_xml_files": len(all_xml),
    "parse_errors": errors
}

(OUT / "AI_RULES.json").write_text(json.dumps(rules, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "TRIGGER_FILE_STATS.json").write_text(json.dumps(file_stats, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "AI_RULES_SUMMARY.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "AI_TEST_CATALOG.json").write_text(json.dumps({
    k: {"occurrences": v, "parameters": param_values[k].most_common(100)}
    for k, v in test_counts.most_common()
}, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "AI_BEHAVIOR_CATALOG.json").write_text(json.dumps({
    "counts": behavior_counts.most_common(),
    "profile_xml_occurrences": {k: len(v) for k, v in behavior_contexts.items()}
}, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "DUPLICATE_AI_RULES.json").write_text(json.dumps([
    {"sha256": k, "occurrences": len(v), "locations": v}
    for k, v in rule_hashes.items() if len(v) > 1
], ensure_ascii=False, indent=2), encoding="utf-8")

with (OUT / "AI_RULES.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=[
        "file","index","conditions","variety","behavior","tendency","Attribute"
    ])
    w.writeheader()
    for r in rules:
        w.writerow({
            "file": r["file"], "index": r["index"],
            "conditions": " AND ".join(
                f'{x["test"]}({x["param"]})' for x in r["conditions"]
            ),
            "variety": r["variety"], "behavior": r["behavior"],
            "tendency": r["tendency"], "Attribute": r["Attribute"]
        })

report = [
    "# Deep Pass 11 — AI Rule Reconstruction", "",
    "## Summary",
    "```json", json.dumps(summary, ensure_ascii=False, indent=2), "```",
    "## Condition tests"
]
for k, v in test_counts.most_common():
    report.append(f"- `{k}` — {v}")
report += ["", "## Behaviors"]
for k, v in behavior_counts.most_common():
    report.append(f"- `{k}` — {v}")
report += ["", "## Most common parameter values"]
for k, v in test_counts.most_common():
    report.append(f"### {k}")
    report.extend(f"- `{param}`: {count}" for param, count in param_values[k].most_common(12))
(OUT / "DEEP_PASS_11_REPORT.md").write_text("\n".join(report), encoding="utf-8")

print("===== DEEP PASS 11 SUMMARY =====")
print(json.dumps(summary, ensure_ascii=False, indent=2))
print("\n===== CONDITION TESTS =====")
for k, v in test_counts.most_common():
    print(f"{k}: {v} | params={param_values[k].most_common(8)}")
print("\n===== BEHAVIORS =====")
for k, v in behavior_counts.most_common():
    print(f"{k}: {v}")
print("\n===== FILES WITH MOST RULES =====")
for x in sorted(file_stats, key=lambda x: x["trigger_count"], reverse=True)[:20]:
    print(x)
print("\nReports:", OUT)
