import json, struct, re, csv
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
EV = BASE / "evidence"

DATA = json.loads((EV / "DEEP_ORD_ORL_ANALYSIS.json").read_text())

def unpack(d):
    if not d.startswith(b"\x10\xfb"):
        return d
    expected = int.from_bytes(d[2:5], "big")
    src, out, ended = 5, bytearray(), False

    def literal(n):
        nonlocal src
        if src+n > len(d):
            raise ValueError("Truncated literal")
        out.extend(d[src:src+n])
        src += n

    while src < len(d):
        c = d[src]
        src += 1
        if c < 0x80:
            b = d[src]
            src += 1
            nl, n = c & 3, ((c & 0x1c) >> 2) + 3
            dist = (((c & 0x60) << 3) | b) + 1
        elif c < 0xc0:
            b1, b2 = d[src:src+2]
            src += 2
            nl, n = (b1 >> 6) & 3, (c & 0x3f) + 4
            dist = (((b1 & 0x3f) << 8) | b2) + 1
        elif c < 0xe0:
            b1, b2, b3 = d[src:src+3]
            src += 3
            nl, n = c & 3, (((c & 0x0c) << 6) | b3) + 5
            dist = (((c & 0x10) << 12) | (b1 << 8) | b2) + 1
        elif c < 0xfc:
            literal((c & 0x1f) * 4 + 4)
            continue
        else:
            literal(c & 3)
            ended = True
            break

        literal(nl)
        if dist > len(out) or len(out)+n > expected:
            raise ValueError("Invalid back-reference")
        for _ in range(n):
            out.append(out[-dist])

    if not ended or len(out) != expected:
        raise ValueError("Invalid RefPack output")
    return bytes(out)

def cstr(b, off):
    if off >= len(b):
        return ""
    end = b.find(b"\0", off)
    if end < 0:
        return ""
    return b[off:end].decode("ascii", "replace")

def reconstruct():
    groups = {}
    for f in DATA["file_details"]:
        if f["ext"] in (".ord", ".orl"):
            key = (str(Path(f["path"]).parent), f["stem"])
            groups.setdefault(key, {})[f["ext"]] = f["path"]

    objects, errors = {}, []
    for key, g in groups.items():
        if ".ord" not in g or ".orl" not in g:
            continue
        try:
            a = unpack((ROOT / g[".ord"]).read_bytes())
            b = unpack((ROOT / g[".orl"]).read_bytes())
            elf = a + b
            h = struct.unpack_from("<16sHHIIIIIHHHHHH", elf, 0)
            shoff, shnum, shstrndx = h[6], h[12], h[13]
            secs = [
                struct.unpack_from("<IIIIIIIIII", elf, shoff+i*40)
                for i in range(shnum)
            ]
            ss = secs[shstrndx]
            names = elf[ss[4]:ss[4]+ss[5]]
            byname = {cstr(names, s[0]): s for s in secs}
            ds = byname[".data"]
            data = elf[ds[4]:ds[4]+ds[5]]
            rel = byname[".rel.data"]
            reloc = []
            for off in range(rel[4], rel[4]+rel[5], 8):
                roff, rinfo = struct.unpack_from("<II", elf, off)
                if roff + 4 <= len(data):
                    target = struct.unpack_from("<I", data, roff)[0]
                    reloc.append({
                        "source": roff,
                        "symbol": rinfo >> 8,
                        "type": rinfo & 255,
                        "target": target
                    })
            objects[key] = {"data": data, "relocations": reloc}
        except Exception as e:
            errors.append({"object": list(key), "error": str(e)})
    return objects, errors

# Допускаем двойные и множественные подчёркивания.
# Ищем по всей секции .data, а не только от offset 0x0E.
PATTERN = re.compile(rb'(?<![A-Za-z0-9_])[A-Za-z0-9_]+_[dfhst]\x00')

print("Reconstructing ELF objects...")
objects, errors = reconstruct()
print("Objects:", len(objects), "Errors:", len(errors))

records = []
all_names = defaultdict(list)
family_summary = defaultdict(lambda: {
    "objects": 0, "matches": 0, "suffixes": Counter(),
    "unique_names": set(), "objects_with_matches": 0
})

for key, obj in objects.items():
    family, object_name = key
    data = obj["data"]
    reloc = obj["relocations"]

    matches = []
    for m in PATTERN.finditer(data):
        name = m.group()[:-1].decode("ascii")
        base, suffix = name.rsplit("_", 1)
        rec = {
            "start": m.start(),
            "end": m.end(),
            "name": name,
            "base_id": base,
            "suffix": suffix
        }
        matches.append(rec)
        all_names[name].append({
            "container": family,
            "object": object_name,
            "offset": m.start()
        })

    # Группируем непосредственно соседние NUL-terminated имена.
    clusters = []
    for m in matches:
        if not clusters or m["start"] != clusters[-1]["end"]:
            clusters.append({
                "start": m["start"],
                "end": m["end"],
                "count": 1,
                "names": [m["name"]]
            })
        else:
            c = clusters[-1]
            c["end"] = m["end"]
            c["count"] += 1
            c["names"].append(m["name"])

    # Проверяем, попадают ли цели релокаций внутрь строк.
    target_hits = []
    for r in reloc:
        for m in matches:
            if m["start"] <= r["target"] < m["end"]:
                target_hits.append({
                    "source": r["source"],
                    "target": r["target"],
                    "name": m["name"],
                    "string_start": m["start"],
                    "relative_offset": r["target"] - m["start"]
                })
                break

    fc = family_summary[family]
    fc["objects"] += 1
    fc["matches"] += len(matches)
    fc["suffixes"].update(x["suffix"] for x in matches)
    fc["unique_names"].update(x["name"] for x in matches)
    if matches:
        fc["objects_with_matches"] += 1

    records.append({
        "container": family,
        "object": object_name,
        "data_size": len(data),
        "name_matches": len(matches),
        "unique_base_ids": len(set(x["base_id"] for x in matches)),
        "suffix_counts": dict(Counter(x["suffix"] for x in matches)),
        "clusters": clusters,
        "cluster_count": len(clusters),
        "largest_cluster": max(
            (x["count"] for x in clusters), default=0
        ),
        "relocation_count": len(reloc),
        "relocation_targets_inside_names": len(target_hits),
        "relocation_name_hits": target_hits[:100],
        "names": matches
    })

summary = {
    "objects_loaded": len(objects),
    "reconstruction_errors": errors,
    "objects": records,
    "family_summary": {}
}

for family, x in sorted(family_summary.items()):
    summary["family_summary"][family] = {
        "objects": x["objects"],
        "objects_with_matches": x["objects_with_matches"],
        "total_matches": x["matches"],
        "unique_names": len(x["unique_names"]),
        "suffix_counts": dict(x["suffixes"])
    }

# Имена, встречающиеся в нескольких объектах.
shared = {
    name: locations
    for name, locations in all_names.items()
    if len(locations) > 1
}
summary["shared_names"] = {
    "unique_names_repeated": len(shared),
    "examples": dict(list(sorted(shared.items()))[:500])
}

json_path = EV / "ALL_RESOURCE_NAMES_ANALYSIS.json"
json_path.write_text(json.dumps(summary, indent=2))

csv_path = EV / "ALL_RESOURCE_NAMES_ANALYSIS.csv"
with csv_path.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "container", "object", "offset", "end",
        "name", "base_id", "suffix"
    ])
    for r in records:
        for n in r["names"]:
            w.writerow([
                r["container"], r["object"], n["start"],
                n["end"], n["name"], n["base_id"], n["suffix"]
            ])

report = [
    "# Full Resource Name Scan",
    "",
    f"- Objects reconstructed: {len(objects)}",
    f"- Reconstruction errors: {len(errors)}",
    f"- Unique repeated names: {len(shared)}",
    "",
    "## Family summary",
    "",
    "| Family | Objects | With names | Matches | Unique names |",
    "|---|---:|---:|---:|---:|"
]

for family, x in sorted(summary["family_summary"].items()):
    report.append(
        f"| {family} | {x['objects']} | "
        f"{x['objects_with_matches']} | {x['total_matches']} | "
        f"{x['unique_names']} |"
    )

report += ["", "## Largest name clusters", ""]
for r in sorted(records, key=lambda x: x["largest_cluster"], reverse=True)[:30]:
    report.append(
        f"- {r['container']} / {r['object']}: "
        f"{r['cluster_count']} clusters; "
        f"largest={r['largest_cluster']}; "
        f"matches={r['name_matches']}; "
        f"relocation hits={r['relocation_targets_inside_names']}"
    )

md_path = EV / "ALL_RESOURCE_NAMES_ANALYSIS.md"
md_path.write_text("\n".join(report) + "\n")

print("\n===== FAMILY SUMMARY =====")
for family, x in sorted(summary["family_summary"].items()):
    print(family)
    print(" Objects:", x["objects"])
    print(" Objects with names:", x["objects_with_matches"])
    print(" Total matches:", x["total_matches"])
    print(" Unique names:", x["unique_names"])
    print(" Suffixes:", x["suffix_counts"])

print("\nRepeated names:", len(shared))
print("Reconstruction errors:", len(errors))
print("JSON:", json_path)
print("CSV:", csv_path)
print("REPORT:", md_path)
