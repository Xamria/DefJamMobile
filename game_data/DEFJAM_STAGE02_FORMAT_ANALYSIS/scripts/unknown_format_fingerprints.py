from pathlib import Path
from collections import Counter, defaultdict
import json, math, re

base = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
root = base / "extracted_big_containers"
evidence = base / "evidence"
reports = base / "reports"

targets = {
    ".o", ".ssh", ".asf", ".hdr", ".ord", ".orl",
    ".mnl", ".mus", ".abk", ".dat", ".irr"
}

def entropy(data):
    if not data:
        return 0.0
    counts = Counter(data)
    n = len(data)
    return round(-sum((v/n)*math.log2(v/n) for v in counts.values()), 3)

def strings(data, minimum=5):
    found = re.findall(rb"[\x20-\x7e]{%d,}" % minimum, data)
    return [x.decode("ascii", "replace") for x in found[:25]]

stats = defaultdict(lambda: {
    "count": 0, "bytes": 0, "sizes": [],
    "headers": Counter(), "entropy": [],
    "samples": []
})
errors = []
xml_candidates = []
total = 0

for p in sorted(root.rglob("*")):
    if not p.is_file() or p.suffix.lower() not in targets:
        continue

    ext = p.suffix.lower()
    try:
        size = p.stat().st_size
        with p.open("rb") as f:
            head = f.read(65536)

        total += 1
        item = stats[ext]
        item["count"] += 1
        item["bytes"] += size
        item["sizes"].append(size)
        item["entropy"].append(entropy(head))

        prefix = head[:16].hex()
        item["headers"][prefix] += 1

        stripped = head.lstrip()
        if stripped.startswith(b"<?xml") or stripped.startswith(b"<"):
            xml_candidates.append({
                "path": p.relative_to(root).as_posix(),
                "size": size,
                "beginning": head[:180].decode("utf-8", "replace")
            })

        if len(item["samples"]) < 20:
            item["samples"].append({
                "path": p.relative_to(root).as_posix(),
                "size": size,
                "header_hex": head[:64].hex(" "),
                "entropy_64k": entropy(head),
                "strings": strings(head)
            })

    except Exception as e:
        errors.append({"path": str(p), "error": str(e)})

result = {
    "files_scanned": total,
    "errors": errors,
    "extensions": {},
    "xml_candidates": xml_candidates
}

for ext, item in sorted(stats.items()):
    sizes = sorted(item["sizes"])
    ent = sorted(item["entropy"])
    result["extensions"][ext] = {
        "count": item["count"],
        "total_bytes": item["bytes"],
        "min_size": sizes[0] if sizes else 0,
        "median_size": sizes[len(sizes)//2] if sizes else 0,
        "max_size": sizes[-1] if sizes else 0,
        "median_entropy": ent[len(ent)//2] if ent else 0,
        "common_16_byte_headers": [
            {"header": h, "count": n}
            for h, n in item["headers"].most_common(12)
        ],
        "samples": item["samples"]
    }

target = evidence / "UNKNOWN_FORMAT_FINGERPRINTS.json"
target.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")

lines = [
    "# Отпечатки неизвестных игровых форматов",
    "",
    f"Исследовано файлов: {total}",
    f"Ошибок: {len(errors)}",
]

for ext, item in result["extensions"].items():
    lines += [
        "",
        f"## {ext}",
        f"- Файлов: {item['count']}",
        f"- Всего байт: {item['total_bytes']}",
        f"- Размер min/median/max: {item['min_size']} / "
        f"{item['median_size']} / {item['max_size']}",
        f"- Медианная энтропия: {item['median_entropy']}",
        "- Частые заголовки:"
    ]
    for h in item["common_16_byte_headers"]:
        lines.append(f"  - `{h['header']}`: {h['count']}")

    for sample in item["samples"][:5]:
        lines += [
            f"- Пример `{sample['path']}` ({sample['size']} байт)",
            f"  - Заголовок: `{sample['header_hex']}`",
            f"  - Энтропия: {sample['entropy_64k']}",
            f"  - Строки: {sample['strings'][:8]}"
        ]

lines += ["", "## XML-кандидаты"]
for x in xml_candidates[:100]:
    lines.append(f"- `{x['path']}` ({x['size']} байт): `{x['beginning'][:100]}`")

report = reports / "UNKNOWN_FORMAT_FINGERPRINTS.md"
report.write_text("\n".join(lines) + "\n", encoding="utf-8")

print("===== ОТПЕЧАТКИ НЕИЗВЕСТНЫХ ФОРМАТОВ =====")
print("Файлов исследовано:", total)
print("Ошибок:", len(errors))

for ext, item in result["extensions"].items():
    print(f"\n{ext}: {item['count']} файлов")
    print("  Размеры:", item["min_size"], item["median_size"], item["max_size"])
    print("  Медианная энтропия:", item["median_entropy"])
    print("  Частые заголовки:")
    for h in item["common_16_byte_headers"][:5]:
        print("   ", h)

print("\nXML-кандидатов:", len(xml_candidates))
print("JSON:", target)
print("Отчёт:", report)
