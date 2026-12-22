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

def scan_name_table(data):
    """
    Ищет непрерывную последовательность NUL-terminated ASCII ID.
    Начальная точка 0x0E подтверждена на исследованных объектах.
    Граница считается предполагаемой, а не доказанной.
    """
    pos = 0x0e
    entries = []
    pattern = re.compile(r"^[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*_[dfhst]$")

    while pos < len(data):
        end = data.find(b"\0", pos)
        if end < 0:
            break
        raw = data[pos:end]
        if not raw or any(x < 32 or x > 126 for x in raw):
            break
        value = raw.decode("ascii", "replace")
        if not pattern.match(value):
            break
        entries.append({
            "offset": pos,
            "end": end + 1,
            "name": value,
            "suffix": value[-1]
        })
        pos = end + 1

    return {
        "start": 0x0e,
        "end": pos if entries else None,
        "bytes": pos - 0x0e if entries else 0,
        "entry_count": len(entries),
        "entries": entries,
        "next_bytes": data[pos:pos+32].hex() if entries else data[:32].hex()
    }

print("Reconstructing 306 ELF objects...")
objects, errors = reconstruct()
print("Objects:", len(objects), "Errors:", len(errors))

records = []
families = defaultdict(list)

for key, obj in objects.items():
    data = obj["data"]
    table = scan_name_table(data)
    relocs = obj["relocations"]
    boundary = table["end"]

    before = []
    after = []
    inside = []
    for r in relocs:
        if boundary is None:
            continue
        if r["source"] < boundary:
            before.append(r)
        else:
            after.append(r)
        if boundary <= r["source"] < boundary + 256:
            inside.append(r)

    suffixes = Counter(x["suffix"] for x in table["entries"])
    prefixes = Counter()
    for x in table["entries"]:
        name = x["name"]
        prefixes[re.sub(r"_[dfhst]$", "", name)] += 1

    family = key[0]
    rec = {
        "container": family,
        "object": key[1],
        "data_size": len(data),
        "name_table_start": table["start"],
        "name_table_end_candidate": boundary,
        "name_table_bytes": table["bytes"],
        "name_count": table["entry_count"],
        "suffix_counts": dict(suffixes),
        "unique_base_ids": len(prefixes),
        "relocation_count": len(relocs),
        "relocations_before_candidate_end": len(before),
        "relocations_after_candidate_end": len(after),
        "relocations_within_256_after_end": len(inside),
        "first_relocation_source": min(
            (r["source"] for r in relocs), default=None
        ),
        "first_relocation_target": (
            next((r["target"] for r in relocs), None)
        ),
        "next_bytes_after_table": table["next_bytes"],
        "first_names": [x["name"] for x in table["entries"][:15]],
        "last_names": [x["name"] for x in table["entries"][-5:]]
    }
    records.append(rec)
    families[family].append(rec)

summary = {
    "objects_loaded": len(objects),
    "reconstruction_errors": errors,
    "objects_with_name_table": sum(r["name_count"] > 0 for r in records),
    "objects_without_name_table": sum(r["name_count"] == 0 for r in records),
    "family_summary": {},
    "objects": records
}

for family, items in sorted(families.items()):
    valid = [x for x in items if x["name_count"]]
    ends = Counter(x["name_table_end_candidate"] for x in valid)
    counts = Counter(x["name_count"] for x in valid)
    summary["family_summary"][family] = {
        "objects": len(items),
        "objects_with_table": len(valid),
        "total_names": sum(x["name_count"] for x in valid),
        "median_name_count": (
            sorted(x["name_count"] for x in valid)[len(valid)//2]
            if valid else 0
        ),
        "common_table_end_candidates": ends.most_common(15),
        "common_name_counts": counts.most_common(15),
        "relocations_before_end_total": sum(
            x["relocations_before_candidate_end"] for x in items
        ),
        "relocations_after_end_total": sum(
            x["relocations_after_candidate_end"] for x in items
        )
    }

json_path = EV / "RESOURCE_NAME_TABLE_ANALYSIS_V2.json"
json_path.write_text(json.dumps(summary, indent=2))

csv_path = EV / "RESOURCE_NAME_TABLE_ANALYSIS_V2.csv"
fields = [
    "container", "object", "data_size",
    "name_table_end_candidate", "name_table_bytes",
    "name_count", "unique_base_ids", "suffix_counts",
    "relocation_count", "relocations_before_candidate_end",
    "relocations_after_candidate_end",
    "first_relocation_source", "first_relocation_target"
]
with csv_path.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in records:
        row = dict(r)
        row["suffix_counts"] = json.dumps(row["suffix_counts"])
        w.writerow({k: row.get(k) for k in fields})

md = [
    "# Resource Name Table Analysis",
    "",
    f"- Reconstructed objects: {len(objects)}",
    f"- Reconstruction errors: {len(errors)}",
    f"- Objects with candidate name table: {summary['objects_with_name_table']}",
    "",
    "## Family summary",
    "",
    "| Family | Objects | With table | Total names | Common end candidates |",
    "|---|---:|---:|---:|---|"
]
for family, s in sorted(summary["family_summary"].items()):
    short = ", ".join(
        f"0x{off:X} ({n})" for off, n in s["common_table_end_candidates"][:5]
    )
    md.append(
        f"| `{family}` | {s['objects']} | {s['objects_with_table']} "
        f"| {s['total_names']} | {short} |"
    )

md += [
    "",
    "## Interpretation limits",
    "",
    "The end offset is a candidate based on consecutive NUL-terminated "
    "identifier strings. It is not yet a proven format boundary.",
    "Relocations are compared against that candidate boundary; their "
    "presence or absence alone does not establish field semantics.",
    ""
]
(EV / "RESOURCE_NAME_TABLE_ANALYSIS_V2.md").write_text("\n".join(md))

print("\n===== FAMILY SUMMARY =====")
for family, s in sorted(summary["family_summary"].items()):
    print("\n", family)
    print("Objects:", s["objects"])
    print("With name table:", s["objects_with_table"])
    print("Total names:", s["total_names"])
    print("Common end offsets:", s["common_table_end_candidates"][:8])
    print("Relocations before/after:",
          s["relocations_before_end_total"],
          s["relocations_after_end_total"])

print("\nJSON:", json_path)
print("CSV:", csv_path)
print("REPORT:", EV / "RESOURCE_NAME_TABLE_ANALYSIS_V2.md")
