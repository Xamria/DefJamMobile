from pathlib import Path
import struct, shutil, json

root = Path.home() / "storage/shared/Download/Def.Jam.Fight.for.NY_PS2"
out = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"

total = 0
count = 0
unsafe = []
duplicates = {}
largest = []
containers = 0

for p in sorted(root.rglob("*")):
    if not p.is_file():
        continue
    with p.open("rb") as f:
        magic = f.read(4)
    if magic not in (b"BIGF", b"BIG4"):
        continue

    d = p.read_bytes()
    containers += 1
    n = struct.unpack(">I", d[8:12])[0]
    pos = 24

    for i in range(n):
        end = d.find(b"\0", pos)
        if end < 0:
            break
        name = d[pos:end].decode("ascii", "replace")
        if i == 0:
            offset = struct.unpack(">I", d[16:20])[0]
            size = struct.unpack(">I", d[20:24])[0]
        else:
            offset = struct.unpack(">I", d[pos-8:pos-4])[0]
            size = struct.unpack(">I", d[pos-4:pos])[0]

        rel = (Path(p.relative_to(root).as_posix() + ".contents") / name.replace("\\", "/"))
        if rel.is_absolute() or ".." in rel.parts:
            unsafe.append({"container": str(p.relative_to(root)), "name": name})

        key = str(rel).lower()
        duplicates.setdefault(key, []).append(str(p.relative_to(root)) + "::" + name)

        total += size
        count += 1
        largest.append((size, str(p.relative_to(root)), name))
        pos = end + 9

usage = shutil.disk_usage(Path.home())
dup = {k:v for k,v in duplicates.items() if len(v) > 1}
largest.sort(reverse=True)

report = {
    "containers": containers,
    "entries": count,
    "total_uncompressed_bytes": total,
    "total_uncompressed_gib": round(total / 1024**3, 3),
    "free_bytes": usage.free,
    "free_gib": round(usage.free / 1024**3, 3),
    "space_sufficient_with_15_percent_margin": usage.free >= total * 1.15,
    "unsafe_paths": unsafe[:30],
    "duplicate_output_paths": dup,
    "largest_20": [
        {"size": s, "container": c, "name": n}
        for s,c,n in largest[-20:][::-1]
    ]
}

target = out / "evidence" / "BIG_EXTRACTION_ESTIMATE.json"
target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")

for k,v in report.items():
    if k not in ("largest_20", "duplicate_output_paths", "unsafe_paths"):
        print(f"{k}: {v}")
print("unsafe_paths:", len(unsafe))
print("duplicate_output_paths:", len(dup))
print("\nКрупнейшие ресурсы:")
for x in report["largest_20"][:10]:
    print(x)
print("\nОтчёт:", target)
