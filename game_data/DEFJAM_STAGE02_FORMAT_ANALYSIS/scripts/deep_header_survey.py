from pathlib import Path
from collections import Counter, defaultdict
import json, math

base = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
root = base / "extracted_big_containers"
evidence = base / "evidence"
reports = base / "reports"

signatures = {
    b"BIGF": "BIGF",
    b"BIG4": "BIG4",
    b"\x7fELF": "ELF",
    b"VAGp": "VAG",
    b"RIFF": "RIFF",
    b"OggS": "OGG",
    b"ID3": "MP3",
    b"\x89PNG\r\n\x1a\n": "PNG",
    b"DDS ": "DDS",
    b"BM": "BMP",
    b"MPC": "MPC",
    b"SODB": "SODB",
    b"LOCH": "LOCH",
    b"SHPS": "SHPS",
    b"RESET": "RESET",
    b"SPYCAM": "SPYCAM",
    b"TAG": "TAG",
}

ext_stats = defaultdict(Counter)
magic_stats = Counter()
matrix = defaultdict(Counter)
nested = []
samples = defaultdict(list)
errors = []
total = 0

for p in sorted(root.rglob("*")):
    if not p.is_file():
        continue
    total += 1
    ext = p.suffix.lower() or "[no extension]"

    try:
        size = p.stat().st_size
        with p.open("rb") as f:
            head = f.read(65536)

        found = []
        for sig, label in signatures.items():
            if head.startswith(sig):
                found.append(label)

        if not found:
            stripped = head.lstrip()
            if stripped.startswith((b"<?xml", b"<")):
                found = ["TEXT_XML"]
            elif head and all(
                x in (9, 10, 13) or 32 <= x <= 126
                for x in head[:min(len(head), 256)]
            ):
                found = ["TEXT"]
            else:
                found = ["UNKNOWN"]

        primary = found[0]
        ext_stats[ext][primary] += 1
        magic_stats[primary] += 1
        matrix[ext][primary] += 1

        if len(samples[ext]) < 5:
            samples[ext].append({
                "path": p.relative_to(root).as_posix(),
                "size": size,
                "signature": primary,
                "header_hex": head[:32].hex(" ")
            })

        # Поиск вложенных контейнерных сигнатур в первых 64 KiB.
        for sig, label in ((b"BIGF", "BIGF"), (b"BIG4", "BIG4")):
            positions = []
            start = 1
            while True:
                pos = head.find(sig, start)
                if pos < 0:
                    break
                positions.append(pos)
                start = pos + 1
            if positions:
                nested.append({
                    "path": p.relative_to(root).as_posix(),
                    "size": size,
                    "container_magic_at_zero": head.startswith(sig),
                    "magic": label,
                    "embedded_offsets_first_64k": positions[:30],
                    "embedded_count_first_64k": len(positions)
                })

    except Exception as e:
        errors.append({
            "path": p.relative_to(root).as_posix(),
            "error": str(e)
        })

result = {
    "files_scanned": total,
    "errors": errors,
    "signature_counts": dict(magic_stats.most_common()),
    "extension_signature_matrix": {
        ext: dict(counts.most_common())
        for ext, counts in sorted(matrix.items())
    },
    "extension_samples": dict(samples),
    "big_container_signature_hits": nested
}

target = evidence / "DEEP_HEADER_SURVEY.json"
target.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")

lines = [
    "# Глубокая проверка заголовков ресурсов",
    "",
    f"Файлов проверено: {total}",
    f"Ошибок чтения: {len(errors)}",
    "",
    "## Сигнатуры",
]
for name, count in magic_stats.most_common():
    lines.append(f"- {name}: {count}")

lines += ["", "## Форматы по расширениям"]
for ext, counts in sorted(matrix.items()):
    lines.append(f"\n### {ext}")
    for name, count in counts.most_common():
        lines.append(f"- {name}: {count}")

lines += [
    "",
    "## Вложенные BIGF/BIG4 сигнатуры",
    f"Файлов с обнаруженными сигнатурами: {len(nested)}",
]
for item in nested[:100]:
    lines.append(
        f"- `{item['path']}`: {item['magic']}, "
        f"в начале файла={item['container_magic_at_zero']}, "
        f"смещения={item['embedded_offsets_first_64k']}"
    )

report = reports / "DEEP_HEADER_SURVEY.md"
report.write_text("\n".join(lines) + "\n", encoding="utf-8")

print("===== ГЛУБОКАЯ ПРОВЕРКА ЗАГОЛОВКОВ =====")
print("Файлов:", total)
print("Ошибок:", len(errors))
print("\nСигнатуры:")
for name, count in magic_stats.most_common():
    print(f"  {name}: {count}")

print("\nОсновные расширения и сигнатуры:")
for ext in (".big", ".o", ".ssh", ".irr", ".asf",
            ".hdr", ".ord", ".orl", ".mnl", ".mus",
            ".abk", ".viv", ".xml", ".dat"):
    if ext in matrix:
        print(f"\n{ext}:")
        for name, count in matrix[ext].most_common(8):
            print(f"  {name}: {count}")

print("\nФайлов с BIGF/BIG4 внутри первых 64 KiB:", len(nested))
print("JSON:", target)
print("Отчёт:", report)
