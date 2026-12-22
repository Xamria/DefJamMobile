import os, sys, json, csv, math, struct, hashlib
from pathlib import Path
from collections import Counter

GAME = Path(sys.argv[1])
OUT = Path(sys.argv[2])
INV = OUT.parent / "DEFJAM_STAGE01_INVENTORY" / "INVENTORY.json"

OUT.mkdir(parents=True, exist_ok=True)

MAGICS = {
    b"BIGF": "EA BIGF container",
    b"BIG4": "EA BIG4 container",
    b"VIV ": "VIV candidate",
    b"ELF": "ELF",
    b"VAGp": "Sony VAG audio",
    b"TIM2": "PS2 TIM2 texture",
    b"RIFF": "RIFF container",
    b"FORM": "FORM container",
    b"PS2D": "PS2D candidate",
    b"SShd": "Sony sound header candidate",
    b"SBlk": "Sony sound block candidate",
    b"ID3": "MP3 ID3",
    b"OggS": "Ogg",
    b"PK\x03\x04": "ZIP",
    b"\x1f\x8b": "GZIP",
    b"\x89PNG": "PNG",
    b"\xff\xd8\xff": "JPEG",
    b" DDS ": "DDS candidate",
}

def entropy(data):
    if not data:
        return 0.0
    counts = Counter(data)
    n = len(data)
    return round(-sum((v/n) * math.log2(v/n) for v in counts.values()), 3)

def printable_strings(data, minlen=5):
    out, cur = [], bytearray()
    for b in data:
        if 32 <= b <= 126:
            cur.append(b)
        else:
            if len(cur) >= minlen:
                out.append(cur.decode("ascii", "replace"))
            cur.clear()
    if len(cur) >= minlen:
        out.append(cur.decode("ascii", "replace"))
    return out

def inspect_file(path):
    size = path.stat().st_size
    with path.open("rb") as f:
        head = f.read(65536)
        f.seek(max(0, size - 4096))
        tail = f.read(4096)

    found = []
    for magic, name in MAGICS.items():
        pos = head.find(magic)
        if pos >= 0:
            found.append({"magic": magic.hex(), "name": name, "offset": pos})

    # Поиск известных сигнатур в первых 1 MiB.
    embedded = []
    with path.open("rb") as f:
        scan = f.read(min(size, 1024 * 1024))
    for magic, name in MAGICS.items():
        start = 0
        while True:
            pos = scan.find(magic, start)
            if pos < 0:
                break
            if pos > 0:
                embedded.append({
                    "magic": magic.hex(),
                    "name": name,
                    "offset": pos
                })
            start = pos + 1

    if head.startswith(b"\x7fELF"):
        kind = "ELF"
        details = {
            "class": "32-bit" if head[4] == 1 else "64-bit" if head[4] == 2 else "unknown",
            "endianness": "little" if head[5] == 1 else "big" if head[5] == 2 else "unknown",
        }
        if len(head) >= 20:
            details["machine"] = struct.unpack_from("<H" if head[5] == 1 else ">H", head, 18)[0]
    elif head.startswith((b"BIGF", b"BIG4")):
        kind = "EA BIG container candidate"
        details = {}
        if len(head) >= 12:
            endian = ">"
            details = {
                "declared_size": struct.unpack_from(endian + "I", head, 4)[0],
                "entry_count": struct.unpack_from(endian + "I", head, 8)[0],
                "actual_size": size
            }
            details["header_size_valid"] = details["declared_size"] <= size
            details["entry_count_plausible"] = 0 < details["entry_count"] < 100000
    elif head.startswith(b"VAGp"):
        kind, details = "Sony VAG audio", {}
    elif head.startswith(b"TIM2"):
        kind, details = "PS2 TIM2 texture", {}
    elif head.startswith(b"RIFF"):
        kind, details = "RIFF", {}
    elif head.startswith(b"FORM"):
        kind, details = "FORM", {}
    elif head.startswith(b"PK\x03\x04"):
        kind, details = "ZIP", {}
    elif head.startswith(b"\x1f\x8b"):
        kind, details = "GZIP", {}
    elif head.startswith(b"ID3"):
        kind, details = "MP3", {}
    elif head.startswith(b"OggS"):
        kind, details = "Ogg", {}
    elif head.startswith(b"\x89PNG"):
        kind, details = "PNG", {}
    elif head.startswith(b"\xff\xd8\xff"):
        kind, details = "JPEG", {}
    elif not head:
        kind, details = "EMPTY", {}
    elif b"\x00" not in head[:4096]:
        kind, details = "TEXT_OR_XML_CANDIDATE", {}
    else:
        kind, details = "UNKNOWN_BINARY", {}

    strings = printable_strings(head, 6)[:80]
    return {
        "path": str(path.relative_to(GAME)),
        "size": size,
        "extension": path.suffix.lower(),
        "classification": kind,
        "details": details,
        "entropy_first_64k": entropy(head),
        "header_hex_64": head[:64].hex(),
        "tail_hex_32": tail[-32:].hex(),
        "signatures": found,
        "embedded_signatures_first_1MiB": embedded,
        "strings_first_64KiB": strings
    }

def main():
    if not GAME.is_dir():
        raise SystemExit("ОШИБКА: папка игры не найдена: " + str(GAME))
    if not INV.is_file():
        raise SystemExit("ОШИБКА: не найден архив первого этапа: " + str(INV))

    inventory = json.loads(INV.read_text(encoding="utf-8"))
    results, errors = [], []

    files = sorted(p for p in GAME.rglob("*") if p.is_file() and not p.is_symlink())
    for i, path in enumerate(files, 1):
        try:
            results.append(inspect_file(path))
        except Exception as e:
            errors.append({"path": str(path), "error": str(e)})
        if i % 20 == 0 or i == len(files):
            print(f"Обработано: {i}/{len(files)}")

    counts = Counter(x["classification"] for x in results)
    extensions = Counter(x["extension"] or "[без расширения]" for x in results)
    embedded_total = sum(len(x["embedded_signatures_first_1MiB"]) for x in results)

    (OUT / "FORMAT_ANALYSIS.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "ANALYSIS_ERRORS.json").write_text(
        json.dumps(errors, ensure_ascii=False, indent=2), encoding="utf-8")

    with (OUT / "FILE_SIGNATURES.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["path", "size", "extension", "classification",
                    "entropy_first_64k", "header_hex_64"])
        for x in results:
            w.writerow([x["path"], x["size"], x["extension"],
                        x["classification"], x["entropy_first_64k"],
                        x["header_hex_64"]])

    embedded_rows = []
    for x in results:
        for s in x["embedded_signatures_first_1MiB"]:
            embedded_rows.append([x["path"], s["offset"], s["name"], s["magic"]])
    with (OUT / "EMBEDDED_SIGNATURES.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "offset", "signature", "hex"])
        w.writerows(embedded_rows)

    report = [
        "# DEF JAM — Этап 2: первичный анализ форматов",
        "",
        f"- Файлов в исходной инвентаризации: {len(inventory)}",
        f"- Файлов найдено при повторном обходе: {len(files)}",
        f"- Успешно проанализировано: {len(results)}",
        f"- Ошибок: {len(errors)}",
        f"- Встроенных сигнатур найдено: {embedded_total}",
        "",
        "## Классификация по содержимому",
    ]
    for k, v in counts.most_common():
        report.append(f"- {k}: {v}")
    report += ["", "## Расширения"]
    for k, v in extensions.most_common():
        report.append(f"- `{k}`: {v}")
    report += [
        "",
        "## Ограничения",
        "- Сигнатура является признаком, но не всегда доказательством формата.",
        "- Поиск встроенных сигнатур ограничен первыми 1 MiB каждого файла.",
        "- Контейнеры пока не распаковываются и не изменяются.",
        "- Энтропия не доказывает наличие сжатия или шифрования.",
        "- Неизвестные форматы сохраняются для последующего исследования.",
    ]
    (OUT / "FORMAT_ANALYSIS_REPORT.md").write_text(
        "\n".join(report) + "\n", encoding="utf-8")

    checkpoint = {
        "stage": 2,
        "name": "Первичный анализ форматов",
        "inventory_files": len(inventory),
        "files_found": len(files),
        "files_analyzed": len(results),
        "errors": len(errors),
        "embedded_signatures": embedded_total,
        "classification_counts": dict(counts),
        "complete": len(errors) == 0 and len(files) == len(inventory),
        "verification_required": True,
        "note": "Первичный проход. Требуется ручная проверка структур и сигнатур."
    }
    (OUT / "STAGE02_CHECKPOINT.json").write_text(
        json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n===== ИТОГ =====")
    print(json.dumps(checkpoint, ensure_ascii=False, indent=2))
    print("\nРезультаты:", OUT)

if __name__ == "__main__":
    main()
