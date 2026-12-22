from pathlib import Path
from collections import Counter, defaultdict
import struct, json

base = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
root = base / "extracted_big_containers"
out = base / "evidence" / "WRAPPER_FIELD_ANALYSIS.json"
report = base / "reports" / "WRAPPER_FIELD_ANALYSIS.md"

targets = {".o", ".ord", ".orl", ".ssh", ".asf", ".dat", ".mus", ".abk"}
stats = defaultdict(lambda: {
    "count": 0, "sizes": [],
    "prefixes": Counter(),
    "fields": defaultdict(Counter),
    "inner_headers": Counter(),
    "samples": []
})
errors = []

def u32(data, offset, endian):
    if len(data) < offset + 4:
        return None
    return struct.unpack_from(endian + "I", data, offset)[0]

for p in sorted(root.rglob("*")):
    if not p.is_file() or p.suffix.lower() not in targets:
        continue

    ext = p.suffix.lower()
    try:
        size = p.stat().st_size
        with p.open("rb") as f:
            data = f.read(256)

        s = stats[ext]
        s["count"] += 1
        s["sizes"].append(size)
        s["prefixes"][data[:16].hex()] += 1

        for offset in (2, 4, 6, 8, 10, 12, 16, 20):
            for endian, label in (("<", "LE"), (">", "BE")):
                value = u32(data, offset, endian)
                if value is not None:
                    s["fields"][f"{label}_u32_at_{offset}"][str(value)] += 1

        inner = None
        inner_offset = None

        for magic in (b"\x7fELF", b"SHPS", b"SCHl", b"BNKl"):
            pos = data.find(magic)
            if pos >= 0:
                inner = magic.decode("ascii", "replace")
                inner_offset = pos
                s["inner_headers"][f"{inner}@{pos}"] += 1
                break

        sample = {
            "path": p.relative_to(root).as_posix(),
            "size": size,
            "first_64": data[:64].hex(" "),
            "inner": inner,
            "inner_offset": inner_offset
        }

        if inner == "ELF" and inner_offset is not None:
            e = data[inner_offset:]
            if len(e) >= 24:
                endian = "<" if e[5] == 1 else ">"
                sample["elf"] = {
                    "class": e[4],
                    "data_encoding": e[5],
                    "type": struct.unpack_from(endian+"H", e, 16)[0],
                    "machine": struct.unpack_from(endian+"H", e, 18)[0],
                    "version": u32(e, 20, endian)
                }

        if len(s["samples"]) < 12:
            s["samples"].append(sample)

    except Exception as e:
        errors.append({"path": str(p), "error": str(e)})

result = {"errors": errors, "extensions": {}}
lines = ["# Анализ полей обёрток", "", f"Ошибок чтения: {len(errors)}"]

for ext, s in sorted(stats.items()):
    entry = {
        "count": s["count"],
        "min_size": min(s["sizes"]),
        "median_size": sorted(s["sizes"])[len(s["sizes"])//2],
        "max_size": max(s["sizes"]),
        "common_prefixes": [
            {"hex": h, "count": n}
            for h, n in s["prefixes"].most_common(10)
        ],
        "inner_headers": dict(s["inner_headers"]),
        "field_distributions": {
            name: [
                {"value": value, "count": count}
                for value, count in counter.most_common(12)
            ]
            for name, counter in s["fields"].items()
        },
        "samples": s["samples"]
    }
    result["extensions"][ext] = entry

    lines += [
        "",
        f"## {ext}",
        f"- Файлов: {s['count']}",
        f"- Размер min/median/max: {entry['min_size']} / "
        f"{entry['median_size']} / {entry['max_size']}",
        f"- Внутренние сигнатуры: {entry['inner_headers']}",
        "- Частые префиксы:"
    ]

    for x in entry["common_prefixes"][:6]:
        lines.append(f"  - `{x['hex']}`: {x['count']}")

    for field, values in entry["field_distributions"].items():
        lines.append(f"- {field}: {values[:6]}")

    lines.append("- Образцы:")
    for sample in entry["samples"][:5]:
        lines.append(
            f"  - `{sample['path']}` ({sample['size']} байт), "
            f"inner={sample['inner']}@{sample['inner_offset']}"
        )
        if "elf" in sample:
            lines.append(f"    ELF: {sample['elf']}")

out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
report.write_text("\n".join(lines) + "\n", encoding="utf-8")

print("===== АНАЛИЗ ПОЛЕЙ ОБЁРТОК =====")
print("Ошибок:", len(errors))

for ext, s in sorted(stats.items()):
    print(f"\n{ext}: {s['count']} файлов")
    print("Внутренние сигнатуры:", dict(s["inner_headers"]))
    print("Частые префиксы:")
    for h, n in s["prefixes"].most_common(4):
        print(" ", h, n)

    for field, counter in s["fields"].items():
        if field in (
            "LE_u32_at_2", "BE_u32_at_2",
            "LE_u32_at_4", "BE_u32_at_4",
            "LE_u32_at_6", "BE_u32_at_6"
        ):
            print(" ", field, counter.most_common(5))

print("\nJSON:", out)
print("Отчёт:", report)
