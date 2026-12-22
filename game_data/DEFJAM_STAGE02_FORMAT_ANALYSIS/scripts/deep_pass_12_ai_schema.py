import re, json, collections, hashlib
from pathlib import Path
import xml.etree.ElementTree as ET

BASE = Path(__import__("os").environ["BASE"])
SRC = BASE / "extracted_refpack_xml"
TRIG = "trig"
OUT = BASE / "reports/deep_pass_12"
OUT.mkdir(parents=True, exist_ok=True)

def tag(x):
    return x.split("}")[-1] if "}" in x else x

def parse(p):
    b = p.read_bytes()
    try:
        return ET.fromstring(b), "direct", b
    except Exception:
        pass
    for pattern, method in [
        (rb"<trigger_list\b.*?</trigger_list\s*>", "trigger_fragment"),
        (rb"<artficial_intelligence\b.*?</artficial_intelligence\s*>", "ai_fragment"),
    ]:
        m = re.search(pattern, b, re.S)
        if m:
            try:
                return ET.fromstring(m.group()), method, b
            except Exception:
                pass
    return None, "failed", b

files = list(SRC.rglob("*.xml"))
root_counts = collections.Counter()
tag_counts = collections.Counter()
behavior_text = collections.Counter()
behavior_shapes = collections.Counter()
behavior_examples = []
profiles = []
trigger_errors = []
profile_files = 0
behavior_total = 0
trigger_file_count = 0

for p in files:
    root, method, raw = parse(p)
    is_trigger = p.stem.startswith(TRIG)
    if is_trigger:
        trigger_file_count += 1
        if root is None:
            trigger_errors.append({
                "file": str(p.relative_to(SRC)),
                "size": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "prefix_hex": raw[:96].hex(),
                "prefix_text": raw[:400].decode("utf-8", "replace"),
                "suffix_hex": raw[-64:].hex()
            })
        continue

    if root is None:
        continue

    root_counts[tag(root.tag)] += 1
    if tag(root.tag) == "artficial_intelligence":
        profile_files += 1

    # Traverse with explicit parent tracking.
    stack = [(root, None, 0)]
    while stack:
        node, parent, depth = stack.pop()
        name = tag(node.tag)
        tag_counts[name] += 1

        if name == "behavior":
            behavior_total += 1
            value = (node.text or "").strip()
            children = [(tag(c.tag), (c.text or "").strip()) for c in list(node)]
            shape = {
                "text": value,
                "children": children,
                "attributes": dict(node.attrib),
                "parent": tag(parent.tag) if parent is not None else None
            }
            behavior_shapes[
                (bool(value), tuple(x[0] for x in children),
                 tag(parent.tag) if parent is not None else "")
            ] += 1
            if value:
                behavior_text[value] += 1
            if len(behavior_examples) < 100:
                behavior_examples.append({
                    "file": str(p.relative_to(SRC)),
                    "root": tag(root.tag),
                    "depth": depth,
                    **shape
                })

        for child in reversed(list(node)):
            stack.append((child, node, depth + 1))

    if tag(root.tag) == "artficial_intelligence":
        profiles.append({
            "file": str(p.relative_to(SRC)),
            "root": tag(root.tag),
            "behavior_nodes": sum(1 for x in root.iter() if tag(x.tag) == "behavior"),
            "trigger_refs": sorted(set(re.findall(
                r"trig\d{4}", " ".join((x.text or "") for x in root.iter())
            )))
        })

summary = {
    "xml_files": len(files),
    "trigger_files": trigger_file_count,
    "profile_files": profile_files,
    "profile_roots": dict(root_counts),
    "behavior_nodes": behavior_total,
    "behavior_nonempty_text_values": dict(behavior_text.most_common()),
    "trigger_parse_failures": len(trigger_errors)
}

(OUT / "AI_SCHEMA_SUMMARY.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "BEHAVIOR_NODE_EXAMPLES.json").write_text(
    json.dumps(behavior_examples, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "BEHAVIOR_NODE_SHAPES.json").write_text(
    json.dumps([
        {"text_present": k[0], "children": list(k[1]),
         "parent": k[2], "count": v}
        for k, v in behavior_shapes.most_common()
    ], ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "AI_PROFILE_FILES.json").write_text(
    json.dumps(profiles, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "AI_TAG_COUNTS.json").write_text(
    json.dumps(tag_counts.most_common(), ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "TRIGGER_PARSE_FAILURES.json").write_text(
    json.dumps(trigger_errors, ensure_ascii=False, indent=2), encoding="utf-8")

print("===== DEEP PASS 12 SUMMARY =====")
print(json.dumps(summary, ensure_ascii=False, indent=2))
print("\n===== BEHAVIOR NODE STRUCTURES =====")
for k, v in behavior_shapes.most_common(30):
    print({"text_present": k[0], "children": k[1], "parent": k[2], "count": v})
print("\n===== BEHAVIOR TEXT VALUES =====")
for k, v in behavior_text.most_common():
    print(v, repr(k))
print("\n===== PROFILE EXAMPLES =====")
for x in profiles[:10]:
    print(x)
print("\n===== TRIGGER PARSE FAILURES =====")
for x in trigger_errors:
    print(x["file"], "size=", x["size"], "prefix=", x["prefix_text"][:180])
print("\nReports:", OUT)
