from pathlib import Path
import json, struct

p = Path.home() / "storage/shared/Download/Def.Jam.Fight.for.NY_PS2/ASSETS/V2IP.VIV"
out = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
d = p.read_bytes()

be = lambda x: struct.unpack(">I", x)[0]

count = be(d[8:12])
first_offset = be(d[16:20])
first_size = be(d[20:24])
pos = 24

records = []
errors = []

for i in range(count):
    end = d.find(b"\0", pos)
    if end < 0:
        errors.append(f"Запись {i}: не найден конец имени")
        break

    name = d[pos:end].decode("ascii", "replace")

    if i == 0:
        offset, size = first_offset, first_size
    else:
        meta = pos - 8
        if meta < 0:
            errors.append(f"Запись {i}: неверная позиция метаданных")
            break
        offset = be(d[meta:meta+4])
        size = be(d[meta+4:meta+8])

    finish = offset + size
    inside = finish <= len(d)

    records.append({
        "index": i,
        "name": name,
        "name_pos": pos,
        "offset": offset,
        "size": size,
        "end": finish,
        "inside_file": inside,
        "payload_magic": d[offset:offset+8].hex(" ") if offset < len(d) else ""
    })

    if not inside:
        errors.append(f"{i} {name}: конец {finish} за пределами файла")

    # Следующее имя начинается после NUL и двух 32-битных чисел.
    pos = end + 1 + 8

# Проверка порядка и пересечений диапазонов.
overlaps = []
for a, b in zip(records, records[1:]):
    if b["offset"] < a["end"]:
        overlaps.append({
            "first": a["name"], "second": b["name"],
            "first_end": a["end"], "second_offset": b["offset"]
        })

gaps = []
for a, b in zip(records, records[1:]):
    gaps.append({
        "after": a["name"],
        "before": b["name"],
        "bytes": b["offset"] - a["end"]
    })

summary = {
    "file_size": len(d),
    "declared_count": count,
    "parsed_count": len(records),
    "header_field_0c": be(d[12:16]),
    "first_data_offset": first_offset,
    "first_data_size": first_size,
    "last_record": records[-1] if records else None,
    "all_ranges_inside_file": all(r["inside_file"] for r in records),
    "offsets_monotonic": all(
        records[i+1]["offset"] >= records[i]["offset"]
        for i in range(len(records)-1)
    ),
    "overlap_count": len(overlaps),
    "overlaps": overlaps[:20],
    "gap_samples": gaps[:15],
    "errors": errors
}

(out / "evidence" / "V2IP_TABLE_VALIDATION.json").write_text(
    json.dumps({"summary": summary, "records": records},
               indent=2, ensure_ascii=False) + "\n"
)

print("=== ПРОВЕРКА ТАБЛИЦЫ V2IP ===")
for k, v in summary.items():
    if k not in ("overlaps", "gap_samples", "errors"):
        print(f"{k}: {v}")
print("\nПервые 8 записей:")
for r in records[:8]:
    print(f"{r['index']:3} {r['name']:<24} offset={r['offset']:>10} size={r['size']:>9} end={r['end']}")
print("\nПоследние 5 записей:")
for r in records[-5:]:
    print(f"{r['index']:3} {r['name']:<24} offset={r['offset']:>10} size={r['size']:>9} end={r['end']}")
print("\nОшибки:", errors[:10])
print("Пересечения:", len(overlaps))
print("Промежутки между ресурсами:", gaps[:10])
print("\nПолный JSON: evidence/V2IP_TABLE_VALIDATION.json")
