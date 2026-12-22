import json, struct
from pathlib import Path
from collections import Counter

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
DATA = json.loads((BASE / "evidence/DEEP_ORD_ORL_ANALYSIS.json").read_text())

pairs = {}
for f in DATA["file_details"]:
    if f["ext"] in (".ord", ".orl"):
        key = (str(Path(f["path"]).parent), f["stem"])
        pairs.setdefault(key, {})[f["ext"]] = f["path"]

results = []
counts = Counter()

for key, pair in pairs.items():
    if ".ord" not in pair or ".orl" not in pair:
        continue

    a = (ROOT / pair[".ord"]).read_bytes()
    b = (ROOT / pair[".orl"]).read_bytes()
    combined = a + b

    r = {
        "directory": key[0], "stem": key[1],
        "ord_size": len(a), "orl_size": len(b),
        "combined_size": len(combined),
        "elf_at_zero": a.startswith(b"\x7fELF"),
        "elf_at_six": a[6:10] == b"\x7fELF",
        "status": "NOT_STANDARD_SPLIT_ELF"
    }

    if not r["elf_at_zero"]:
        r["status"] = "WRAPPED_OR_CUSTOM"
        results.append(r)
        counts[r["status"]] += 1
        continue

    if len(a) < 52:
        r["status"] = "TRUNCATED_HEADER"
        results.append(r)
        counts[r["status"]] += 1
        continue

    ident = a[:16]
    if ident[4:7] != b"\x01\x01\x01":
        r["status"] = "UNSUPPORTED_ELF_ENCODING"
        results.append(r)
        counts[r["status"]] += 1
        continue

    h = struct.unpack_from("<HHIIIIIHHHHHH", a, 16)
    typ, machine, version, entry, phoff, shoff, flags, ehsize, phentsize, phnum, shentsize, shnum, shstrndx = h

    r["elf_header"] = {
        "type": typ, "machine": machine, "version": version,
        "section_offset": shoff, "section_entry_size": shentsize,
        "section_count": shnum, "string_section_index": shstrndx
    }

    if shentsize != 40 or shnum == 0 or shstrndx >= shnum:
        r["status"] = "INVALID_SECTION_TABLE_HEADER"
        results.append(r)
        counts[r["status"]] += 1
        continue

    end = shoff + shentsize * shnum
    r["section_table_end"] = end
    r["section_table_inside_ord"] = end <= len(a)
    r["section_table_inside_combined"] = end <= len(combined)

    if end > len(combined):
        r["status"] = "SECTION_TABLE_OUTSIDE_COMBINED"
        results.append(r)
        counts[r["status"]] += 1
        continue

    sections = []
    valid_ranges = True
    for i in range(shnum):
        sh = struct.unpack_from("<IIIIIIIIII", combined, shoff + i*40)
        name, stype, sflags, addr, off, size, link, info, align, entsize = sh
        inside = (off + size <= len(combined)) if size else off <= len(combined)
        if not inside:
            valid_ranges = False
        sections.append({
            "index": i, "name_offset": name, "type": stype,
            "offset": off, "size": size, "link": link,
            "info": info, "alignment": align,
            "entry_size": entsize, "inside": inside
        })

    strsec = sections[shstrndx]
    so, ss = strsec["offset"], strsec["size"]
    names_valid = so + ss <= len(combined)
    names = []

    if names_valid:
        strings = combined[so:so+ss]
        for sec in sections:
            n = sec["name_offset"]
            if n >= len(strings):
                names.append("<BAD_OFFSET>")
            else:
                e = strings.find(b"\0", n)
                if e < 0:
                    e = len(strings)
                names.append(strings[n:e].decode("ascii", "replace"))

    for sec, name in zip(sections, names):
        sec["name"] = name

    r["sections"] = sections
    r["section_ranges_valid"] = valid_ranges
    r["section_names_valid"] = names_valid

    if valid_ranges and names_valid:
        r["status"] = (
            "SPLIT_ELF_CONFIRMED"
            if not r["section_table_inside_ord"]
            else "ELF_COMPLETE_WITHIN_ORD"
        )
    else:
        r["status"] = "ELF_HEADER_BUT_INVALID_SECTION_DATA"

    results.append(r)
    counts[r["status"]] += 1

out = {
    "pairs_checked": len(results),
    "status_counts": dict(counts),
    "results": results
}

p = BASE / "evidence/ALL_ORD_ORL_SPLIT_ELF_SCAN.json"
p.write_text(json.dumps(out, indent=2), encoding="utf-8")

lines = [
    "# All ORD/ORL Split ELF Scan", "",
    f"- Pairs checked: {len(results)}", "",
    "## Results"
]
for status, n in counts.most_common():
    lines.append(f"- {status}: {n}")

lines += ["", "## Confirmed split ELF pairs"]
for r in results:
    if r["status"] == "SPLIT_ELF_CONFIRMED":
        names = [s["name"] for s in r["sections"]]
        lines.append(
            f"- {r['directory']}/{r['stem']}: "
            f"ORD={r['ord_size']}, ORL={r['orl_size']}, "
            f"sections={names}"
        )

report = BASE / "reports/ALL_ORD_ORL_SPLIT_ELF_SCAN.md"
report.write_text("\n".join(lines), encoding="utf-8")

print("===== ALL ORD/ORL PAIRS =====")
print("Pairs checked:", len(results))
for status, n in counts.most_common():
    print(status + ":", n)

print("\nConfirmed split ELF examples:")
for r in results:
    if r["status"] == "SPLIT_ELF_CONFIRMED":
        print(r["directory"], r["stem"],
              "ORD:", r["ord_size"], "ORL:", r["orl_size"],
              "sections:", [s["name"] for s in r["sections"]])

print("\nJSON:", p)
print("Report:", report)
