from pathlib import Path
import struct, json

root = Path.home() / "storage/shared/Download/Def.Jam.Fight.for.NY_PS2"
out = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"

def u32(d, p, endian=">"):
    return struct.unpack(endian + "I", d[p:p+4])[0]

results = []

for path in sorted(root.rglob("*")):
    if not path.is_file():
        continue

    try:
        with path.open("rb") as f:
            head = f.read(4)
        if head not in (b"BIGF", b"BIG4"):
            continue
        d = path.read_bytes()
        errors = []
        records = []

        if len(d) < 24:
            raise ValueError("Файл короче минимального заголовка")

        declared_size = u32(d, 4, "<")
        count = u32(d, 8)
        field_0c = u32(d, 12)
        first_offset = u32(d, 16)
        first_size = u32(d, 20)
        pos = 24

        if declared_size != len(d):
            errors.append(f"Размер в заголовке {declared_size}, реальный {len(d)}")

        if count > 100000:
            raise ValueError(f"Подозрительное число записей: {count}")

        for i in range(count):
            end = d.find(b"\0", pos)
            if end < 0:
                errors.append(f"Запись {i}: конец имени не найден")
                break

            raw_name = d[pos:end]
            name = raw_name.decode("ascii", "replace")

            if not raw_name:
                errors.append(f"Запись {i}: пустое имя")

            if i == 0:
                offset, size = first_offset, first_size
            else:
                offset = u32(d, pos-8)
                size = u32(d, pos-4)

            finish = offset + size
            if finish > len(d):
                errors.append(f"{name}: диапазон выходит за файл")

            records.append({
                "name": name,
                "offset": offset,
                "size": size,
                "end": finish
            })

            pos = end + 9

        overlaps = []
        for a, b in zip(records, records[1:]):
            if b["offset"] < a["end"]:
                overlaps.append([a["name"], b["name"]])

        monotonic = all(
            records[i+1]["offset"] >= records[i]["offset"]
            for i in range(len(records)-1)
        )

        if len(records) != count:
            errors.append(f"Разобрано {len(records)} из {count}")

        if overlaps:
            errors.append(f"Пересечения диапазонов: {len(overlaps)}")

        if not monotonic:
            errors.append("Смещения не монотонны")

        results.append({
            "path": str(path.relative_to(root)),
            "magic": head.decode(),
            "size": len(d),
            "declared_count": count,
            "parsed_count": len(records),
            "field_0c": field_0c,
            "first_offset": first_offset,
            "first_size": first_size,
            "last_record": records[-1] if records else None,
            "monotonic": monotonic,
            "overlaps": len(overlaps),
            "errors": errors,
            "valid": not errors
        })

    except Exception as e:
        results.append({
            "path": str(path.relative_to(root)),
            "valid": False,
            "errors": [str(e)]
        })

summary = {
    "containers_found": len(results),
    "valid": sum(r.get("valid", False) for r in results),
    "failed": sum(not r.get("valid", False) for r in results),
    "BIGF": sum(r.get("magic") == "BIGF" for r in results),
    "BIG4": sum(r.get("magic") == "BIG4" for r in results),
    "total_entries": sum(r.get("parsed_count", 0) for r in results)
}

report = {"summary": summary, "containers": results}

target = out / "evidence" / "ALL_BIG_CONTAINERS_VALIDATION.json"
target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")

print("=== ПОЛНАЯ ПРОВЕРКА BIGF/BIG4 ===")
for k, v in summary.items():
    print(f"{k}: {v}")

print("\nОшибочные контейнеры:")
for r in results:
    if not r.get("valid"):
        print(r["path"], "=>", r.get("errors"))

print("\nПервые 10 контейнеров:")
for r in results[:10]:
    print(r["magic"], r["path"],
          f"записей={r.get('parsed_count')}/{r.get('declared_count')}",
          "OK" if r.get("valid") else "ERROR")

print("\nПолный отчёт:", target)
