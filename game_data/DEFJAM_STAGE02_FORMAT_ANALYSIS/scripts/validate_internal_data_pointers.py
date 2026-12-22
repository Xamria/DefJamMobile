import csv, json
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ev = BASE / "evidence"

objects_data = json.loads((ev/"ALL_306_ELF_SYMBOL_RELOCATION_ANALYSIS.json").read_text())
objects = {
    (o["path"],o["name"]):o["data_size"]
    for o in objects_data["objects"]
}

counts = Counter()
per_object = defaultdict(Counter)
targets = Counter()
target_objects = defaultdict(set)
examples = defaultdict(list)
out_of_range = []
unaligned = []
rows = 0

with (ev/"ALL_RELOCATION_TARGETS.csv").open(newline="") as f:
    for r in csv.DictReader(f):
        rows += 1
        key = (r["path"],r["object"])
        size = objects.get(key)
        source = int(r["offset"])
        addend = int(r["data_word"])
        if size is None:
            counts["missing_object_size"] += 1
            continue

        counts["total"] += 1
        if addend < size:
            counts["target_inside_data"] += 1
            per_object[key]["inside"] += 1
        else:
            counts["target_outside_data"] += 1
            per_object[key]["outside"] += 1
            if len(out_of_range) < 100:
                out_of_range.append({
                    "path":key[0],"object":key[1],
                    "source_offset":source,"target_addend":addend,
                    "data_size":size
                })

        if addend + 4 <= size:
            counts["at_least_4_bytes_available"] += 1
        if addend % 4 == 0:
            counts["target_aligned_4"] += 1
        else:
            counts["target_unaligned"] += 1
            if len(unaligned) < 100:
                unaligned.append({
                    "path":key[0],"object":key[1],
                    "source_offset":source,"target_addend":addend
                })

        if addend == 0:
            counts["zero_addend"] += 1
        targets[addend] += 1
        target_objects[addend].add(key)

        if len(examples[addend]) < 5:
            examples[addend].append({
                "object":key[1],"source_offset":source
            })

        per_object[key]["total"] += 1

print("===== INTERNAL POINTER VALIDATION =====")
for k,v in counts.items():
    print(k, v)
print("CSV rows:", rows)
print("Objects:",len(per_object))

print("\n===== OBJECTS WITH MOST OUT-OF-RANGE TARGETS =====")
for key,c in sorted(per_object.items(),
                    key=lambda x:x[1]["outside"],reverse=True)[:20]:
    if c["outside"]:
        print(key,c)

print("\n===== MOST COMMON TARGET ADDENDS =====")
for value,count in targets.most_common(40):
    print(value,hex(value),"count",count,
          "objects",len(target_objects[value]),
          "examples",examples[value][:3])

print("\n===== PER-OBJECT COVERAGE =====")
valid_objects = sum(
    1 for c in per_object.values()
    if c["total"] and c["outside"] == 0
)
print("Objects with all targets inside .data:",valid_objects)
print("Objects with at least one outside target:",
      sum(1 for c in per_object.values() if c["outside"]))

report = {
    "summary":dict(counts),
    "objects_total":len(per_object),
    "objects_all_targets_inside":valid_objects,
    "most_common_targets":[
        {
            "value":v,"hex":hex(v),"count":n,
            "objects":len(target_objects[v]),
            "examples":examples[v]
        }
        for v,n in targets.most_common(200)
    ],
    "out_of_range_examples":out_of_range,
    "unaligned_examples":unaligned
}
dest=ev/"INTERNAL_DATA_POINTER_VALIDATION.json"
dest.write_text(json.dumps(report,indent=2))
print("\nJSON:",dest)
