import json, re, csv
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
OUT = BASE / "reports/deep_pass_18"
OUT.mkdir(parents=True, exist_ok=True)

profile_file = BASE / "reports/deep_pass_17/NORMALIZED_AI_PROFILES.json"
profiles = json.loads(profile_file.read_text(encoding="utf-8"))

names = sorted({p["profile"] for p in profiles}, key=len, reverse=True)
pattern = re.compile(
    rb"(?<![A-Za-z0-9_])(?:" +
    b"|".join(re.escape(x.encode()) for x in names) +
    rb")(?![A-Za-z0-9_])"
)

roots = [
    BASE / "extracted_big_containers",
    BASE / "extracted_refpack_xml"
]

hits = []
file_counts = Counter()
profile_counts = Counter()
extension_counts = Counter()
errors = []
scanned = 0
total_bytes = 0

for root in roots:
    if not root.exists():
        continue

    for path in root.rglob("*"):
        if not path.is_file():
            continue

        try:
            data = path.read_bytes()
            scanned += 1
            total_bytes += len(data)

            found = list(pattern.finditer(data))
            if not found:
                continue

            rel = str(path.relative_to(root))
            ext = path.suffix.lower() or "[no extension]"
            ids = Counter(m.group().decode() for m in found)

            file_counts[str(root.name)] += 1
            extension_counts[ext] += 1

            for name, count in ids.items():
                profile_counts[name] += count

            record = {
                "root": root.name,
                "file": rel,
                "extension": ext,
                "size": len(data),
                "total_matches": len(found),
                "profile_counts": dict(ids),
                "offsets": [
                    m.start() for m in found[:100]
                ]
            }
            hits.append(record)

        except Exception as e:
            errors.append({"file":str(path),"error":str(e)})

summary = {
    "profile_names": len(names),
    "files_scanned": scanned,
    "bytes_scanned": total_bytes,
    "files_with_profile_references": len(hits),
    "total_reference_occurrences": sum(profile_counts.values()),
    "profiles_referenced": len(profile_counts),
    "profiles_without_ascii_references": sorted(set(names)-set(profile_counts)),
    "references_by_profile": dict(profile_counts.most_common()),
    "files_by_root": dict(file_counts),
    "files_by_extension": dict(extension_counts.most_common()),
    "errors": len(errors)
}

(OUT/"AI_CROSS_REFERENCE_SUMMARY.json").write_text(
    json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8"
)
(OUT/"AI_CROSS_REFERENCE_DETAILS.json").write_text(
    json.dumps(hits,ensure_ascii=False,indent=2),encoding="utf-8"
)
(OUT/"AI_CROSS_REFERENCE_ERRORS.json").write_text(
    json.dumps(errors,ensure_ascii=False,indent=2),encoding="utf-8"
)

with open(OUT/"AI_CROSS_REFERENCE_FILES.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["root","file","extension","size","matches","profiles"])
    for h in hits:
        w.writerow([
            h["root"],h["file"],h["extension"],h["size"],
            h["total_matches"],";".join(h["profile_counts"])
        ])

print("===== DEEP PASS 18 SUMMARY =====")
print(json.dumps(summary,ensure_ascii=False,indent=2))
print("\n===== TOP MATCHING FILES =====")
for h in sorted(hits,key=lambda x:x["total_matches"],reverse=True)[:30]:
    print(h["root"],h["file"],h["total_matches"],h["profile_counts"])
print("\n===== OUTPUT =====")
print(OUT)
