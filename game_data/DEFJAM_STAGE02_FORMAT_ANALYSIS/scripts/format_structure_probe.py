from pathlib import Path
from collections import Counter, defaultdict
import json, struct

base = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
root = base / "extracted_big_containers"
out = base / "evidence" / "FORMAT_STRUCTURE_PROBE.json"
report = base / "reports" / "FORMAT_STRUCTURE_PROBE.md"

targets = {
    ".abk", ".asf", ".dat", ".hdr", ".irr",
    ".mnl", ".mus", ".o", ".ord", ".orl", ".ssh"
}

magics = {
    "ELF": b"\x7fELF",
    "SHPS": b"SHPS",
    "SCHl": b"SCHl",
    "BNKl": b"BNKl",
    "BIGF": b"BIGF",
    "BIG4": b"BIG4",
    "VAGp": b"VAGp",
    "XML": b"<?xml",
}

stats = defaultdict(lambda: {
    "count": 0,
    "sizes": [],
    "headers": Counter(),
    "byte_values": [Counter() for _ in range(32)],
    "magic_offsets": defaultdict(Counter),
    "samples": []
})
errors = []

for p in sorted(root.rglob("*")):
    if not p.is_file() or p.suffix.lower() not in targets:
        continue
    ext = p.suffix.lower()

    try:
        size = p.stat().st_size
        with p.open("rb") as f:
            head = f.read(65536)

        s = stats[ext]
        s["count"] += 1
        s["sizes"].append(size)
        s["headers"][head[:16].hex()] += 1

        for i, b in enumerate(head[:32]):
            s["byte_values"][i][f"{b:02x}"] += 1

        found = {}
        for name, magic in magics.items():
            positions = []
            start = 0
            while True:
                pos = head.find(magic, start)
                if pos < 0:
                    break
                positions.append(pos)
                start = pos + 1
                if len(positions) >= 20:
                    break
            if positions:
                found[name] = positions
                for pos in positions:
                    s["magic_offsets"][name][str(pos)] += 1

        if len(s["samples"]) < 12:
            s["samples"].append({
                "path": p.relative_to(root).as_posix(),
                "size": size,
                "header_hex": head[:96].hex(" "),
                "magic_offsets": found,
                "u32_le": [
                    struct.unpack_from("<I", head, i)[0]
                    for i in range(0, min(32, len(head)-3), 4)
                ],
                "u32_be": [
                    struct.unpack_from(">I", head, i)[0]
                    for i in range(0, min(32, len(head)-3), 4)
                ]
            })

    except Exception as e:
        errors.append({"path": str(p), "error": str(e)})

result = {
    "files_scanned": sum(x["count"] for x in stats.values()),
    "errors": errors,
    "extensions": {}
}

lines = [
    "# Исследование структуры заголовков",
    "",
    f"Файлов: {result['files_scanned']}",
    f"Ошибок: {len(errors)}"
]

for ext, s in sorted(stats.items()):
    sizes = sorted(s["sizes"])
    entry = {
        "count": s["count"],
        "min_size": sizes[0],
        "median_size": sizes[len(sizes)//2],
        "max_size": sizes[-1],
        "common_headers": [
            {"hex": h, "count": n}
            for h, n in s["headers"].most_common(15)
        ],
        "byte_positions": [
            {
                "offset": i,
                "values": [
                    {"byte": b, "count": n}
                    for b, n in c.most_common(8)
                ]
            }
            for i, c in enumerate(s["byte_values"])
        ],
        "magic_offsets": {
            name: dict(counter.most_common(20))
            for name, counter in s["magic_offsets"].items()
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
        "- Частые заголовки:"
    ]

    for h in entry["common_headers"][:8]:
        lines.append(f"  - `{h['hex']}` — {h['count']}")

    lines.append("- Позиции известных сигнатур:")
    for name, offsets in entry["magic_offsets"].items():
        lines.append(f"  - {name}: {offsets}")

    lines.append("- Примеры:")
    for sample in s["samples"][:3]:
        lines.append(
            f"  - `{sample['path']}` ({sample['size']} байт): "
            f"`{sample['header_hex']}`"
        )

out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
report.write_text("\n".join(lines) + "\n", encoding="utf-8")

print("===== СТРУКТУРА ЗАГОЛОВКОВ =====")
print("Файлов:", result["files_scanned"])
print("Ошибок:", len(errors))

for ext, s in sorted(stats.items()):
    print(f"\n{ext}: {s['count']}")
    print("  Размеры:", min(s["sizes"]), sorted(s["sizes"])[len(s["sizes"])//2], max(s["sizes"]))
    print("  Заголовки:")
    for h, n in s["headers"].most_common(5):
        print("   ", h, n)
    print("  Сигнатуры:")
    for name, offsets in s["magic_offsets"].items():
        print("   ", name, dict(offsets.most_common(8)))

print("\nJSON:", out)
print("Отчёт:", report)
