from pathlib import Path
from collections import Counter, defaultdict
import json, csv, math

base = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
root = base / "extracted_big_containers"
evidence = base / "evidence"
reports = base / "reports"
evidence.mkdir(exist_ok=True)
reports.mkdir(exist_ok=True)

files = []
magic_counts = Counter()
extension_counts = Counter()
size_buckets = Counter()
magic_examples = defaultdict(list)
total_bytes = 0

def classify(head):
    signatures = [
        (b"\x7fELF", "ELF"),
        (b"VAGp", "VAG_AUDIO"),
        (b"BIGF", "BIGF_CONTAINER"),
        (b"BIG4", "BIG4_CONTAINER"),
        (b"RIFF", "RIFF"),
        (b"OggS", "OGG"),
        (b"ID3", "MP3_ID3"),
        (b"fLaC", "FLAC"),
        (b"\x89PNG\r\n\x1a\n", "PNG"),
        (b"\xff\xd8\xff", "JPEG"),
        (b"DDS ", "DDS_TEXTURE"),
        (b"BM", "BMP"),
        (b"FORM", "FORM"),
        (b"MPC", "MPC"),
        (b"SODB", "SODB"),
        (b"LOCH", "LOCH"),
        (b"SHPS", "SHPS"),
        (b"RESET", "RESET"),
        (b"SPYCAM", "SPYCAM"),
        (b"TAG", "TAG_PREFIX"),
    ]
    for sig, label in signatures:
        if head.startswith(sig):
            return label
    stripped = head.lstrip()
    if stripped.startswith(b"<?xml") or stripped.startswith(b"<"):
        return "TEXT_XML_CANDIDATE"
    if all((32 <= x <= 126) or x in (9, 10, 13, 0) for x in head):
        return "TEXT_CANDIDATE"
    return "UNKNOWN_BINARY"

for p in sorted(root.rglob("*")):
    if not p.is_file():
        continue
    try:
        size = p.stat().st_size
        with p.open("rb") as f:
            head = f.read(64)
        label = classify(head)
        ext = p.suffix.lower() or "[no extension]"
        total_bytes += size
        magic_counts[label] += 1
        extension_counts[ext] += 1

        if size < 1024:
            bucket = "<1 KiB"
        elif size < 1024**2:
            bucket = "1 KiB–1 MiB"
        elif size < 10*1024**2:
            bucket = "1–10 MiB"
        else:
            bucket = ">=10 MiB"
        size_buckets[bucket] += 1

        item = {
            "path": p.relative_to(root).as_posix(),
            "size": size,
            "extension": ext,
            "classification": label,
            "header_hex": head[:32].hex(" "),
            "header_ascii": "".join(chr(x) if 32 <= x < 127 else "." for x in head[:32])
        }
        files.append(item)

        if len(magic_examples[label]) < 12:
            magic_examples[label].append({
                "path": item["path"],
                "size": size,
                "header_hex": item["header_hex"]
            })
    except Exception as e:
        files.append({
            "path": p.relative_to(root).as_posix(),
            "error": str(e)
        })

result = {
    "files_scanned": len(files),
    "total_bytes": total_bytes,
    "total_gib": round(total_bytes / 1024**3, 3),
    "classifications": dict(magic_counts.most_common()),
    "extensions": dict(extension_counts.most_common()),
    "size_buckets": dict(size_buckets),
    "examples": dict(magic_examples),
    "files": files
}

json_path = evidence / "EXTRACTED_RESOURCE_CLASSIFICATION.json"
json_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")

csv_path = evidence / "EXTRACTED_RESOURCE_CLASSIFICATION.csv"
with csv_path.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f, fieldnames=["path", "size", "extension", "classification",
                       "header_hex", "header_ascii", "error"]
    )
    writer.writeheader()
    for item in files:
        writer.writerow(item)

report = [
    "# Классификация извлечённых игровых ресурсов",
    "",
    f"- Файлов обработано: {len(files)}",
    f"- Общий размер: {total_bytes:,} байт ({total_bytes / 1024**3:.3f} GiB)",
    "",
    "## Классификация по сигнатурам",
]
for name, count in magic_counts.most_common():
    report.append(f"- {name}: {count}")

report += ["", "## Расширения"]
for name, count in extension_counts.most_common():
    report.append(f"- `{name}`: {count}")

report += ["", "## Примеры форматов"]
for name, examples in magic_examples.items():
    report += ["", f"### {name}"]
    for x in examples[:8]:
        report.append(
            f"- `{x['path']}` — {x['size']:,} байт; `{x['header_hex']}`"
        )

report_path = reports / "EXTRACTED_RESOURCE_CLASSIFICATION.md"
report_path.write_text("\n".join(report) + "\n", encoding="utf-8")

print("===== КЛАССИФИКАЦИЯ РЕСУРСОВ =====")
print("Файлов:", len(files))
print("Общий размер GiB:", round(total_bytes / 1024**3, 3))
print("\nФорматы:")
for name, count in magic_counts.most_common():
    print(f"  {name}: {count}")
print("\nРасширения:")
for name, count in extension_counts.most_common(15):
    print(f"  {name}: {count}")
print("\nJSON:", json_path)
print("CSV:", csv_path)
print("Отчёт:", report_path)
