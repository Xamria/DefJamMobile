import json, re, csv, hashlib
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
SRC = BASE / "reports/deep_pass_05/STRUCTURED_GAME_DATA.jsonl"
OUT = BASE / "reports/deep_pass_06"
OUT.mkdir(parents=True, exist_ok=True)

field_counts = defaultdict(Counter)
attribute_counts = defaultdict(Counter)
value_examples = defaultdict(lambda: defaultdict(Counter))
files_by_tag = defaultdict(set)
record_counts = Counter()
interesting = defaultdict(list)
identifiers = Counter()
numeric_values = defaultdict(Counter)

interesting_tags = {
    "behavior", "tendencies", "trigger_list",
    "artficial_intelligence", "tendency_list",
    "attribute_list", "animation", "taunt",
    "camera", "fly_in", "blazin_ko"
}

def short(v):
    if isinstance(v, (dict, list)):
        v = json.dumps(v, ensure_ascii=False)
    return str(v).strip()[:180]

with SRC.open(encoding="utf-8") as f:
    for line_no, line in enumerate(f, 1):
        try:
            r = json.loads(line)
        except Exception:
            continue

        tag = r.get("tag", "UNKNOWN")
        record_counts[tag] += 1
        files_by_tag[tag].add(r.get("file", ""))

        for key, value in r.get("attributes", {}).items():
            attribute_counts[tag][key] += 1
            value_examples[tag]["@" + key][short(value)] += 1

        for key, value in r.get("children", {}).items():
            field_counts[tag][key] += 1

            vals = value if isinstance(value, list) else [value]
            for v in vals:
                s = short(v)
                if s:
                    value_examples[tag][key][s] += 1

                if re.fullmatch(r"[-+]?\d+(?:\.\d+)?", s):
                    numeric_values[tag + "." + key][s] += 1

                for token in re.findall(r"[A-Za-z][A-Za-z0-9_]{2,}", s):
                    identifiers[token] += 1

        if tag.lower() in interesting_tags and len(interesting[tag]) < 12:
            interesting[tag].append(r)

summary = {
    "source": str(SRC),
    "record_counts": record_counts.most_common(),
    "files_per_tag": {
        k: len(v) for k, v in files_by_tag.items()
    },
    "field_presence": {
        tag: dict(counter.most_common())
        for tag, counter in field_counts.items()
    },
    "attribute_presence": {
        tag: dict(counter.most_common())
        for tag, counter in attribute_counts.items()
    },
    "common_values": {},
    "numeric_value_samples": {},
    "frequent_identifiers": identifiers.most_common(300),
}

for tag, fields in value_examples.items():
    summary["common_values"][tag] = {
        field: counter.most_common(15)
        for field, counter in fields.items()
    }

for key, counter in numeric_values.items():
    summary["numeric_value_samples"][key] = counter.most_common(30)

(OUT / "DEEP_PASS_06_SCHEMA_PROFILE.json").write_text(
    json.dumps(summary, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

(OUT / "DEEP_PASS_06_SAMPLES.json").write_text(
    json.dumps(interesting, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

with (OUT / "DEEP_PASS_06_FIELDS.csv").open(
    "w", encoding="utf-8", newline=""
) as f:
    w = csv.writer(f)
    w.writerow(["tag", "field", "record_count", "examples"])
    for tag, fields in field_counts.items():
        for field, count in fields.most_common():
            examples = value_examples[tag][field].most_common(5)
            w.writerow([
                tag, field, count,
                json.dumps(examples, ensure_ascii=False)
            ])

print("===== DEEP PASS 06 =====")
print("Records:", sum(record_counts.values()))
print("\nRecord types:")
for k, v in record_counts.most_common():
    print(f"{k}: {v} records / {len(files_by_tag[k])} files")

print("\nDetailed fields:")
for tag in interesting_tags:
    if tag in field_counts:
        print("\n", tag)
        for field, count in field_counts[tag].most_common():
            examples = value_examples[tag][field].most_common(4)
            print(" ", field, count, examples)

print("\nReports:", OUT)
