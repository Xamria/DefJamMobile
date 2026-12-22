from pathlib import Path
import struct, json, hashlib
from collections import defaultdict

game = Path.home() / "storage/shared/Download/Def.Jam.Fight.for.NY_PS2"
base = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
p = game / "ASSETS/V2CP_3.VIV"
d = p.read_bytes()

be = lambda b: struct.unpack(">I", b)[0]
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
    valid = offset <= len(d) and finish <= len(d)

    payload_hash = (
        hashlib.sha256(d[offset:finish]).hexdigest()
        if valid else None
    )

    records.append({
        "index": i,
        "name": name,
        "offset": offset,
        "size": size,
        "end": finish,
        "inside_file": valid,
        "sha256": payload_hash
    })

    if not valid:
        errors.append(
            f"{i} {name}: диапазон {offset}..{finish}, размер файла {len(d)}"
        )

    pos = end + 9

groups = defaultdict(list)
for r in records:
    groups[r["name"].casefold()].append(r)

duplicates = []
for name, items in groups.items():
    if len(items) > 1:
        duplicates.append({
            "name": name,
            "entries": items,
            "same_size": len({x["size"] for x in items}) == 1,
            "same_sha256": len({x["sha256"] for x in items}) == 1,
            "same_offset": len({x["offset"] for x in items}) == 1
        })

result = {
    "file": str(p),
    "file_size": len(d),
    "declared_count": count,
    "parsed_count": len(records),
    "count_matches": len(records) == count,
    "duplicate_name_groups": len(duplicates),
    "duplicates": duplicates,
    "errors": errors
}

out = base / "evidence/V2CP_3_DUPLICATE_CHECK.json"
out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")

print("=== V2CP_3: ПРОВЕРКА ПОВТОРОВ ===")
print("Размер файла:", len(d))
print("Записей в заголовке:", count)
print("Разобрано записей:", len(records))
print("Количество совпадает:", len(records) == count)
print("Групп повторяющихся имён:", len(duplicates))

for group in duplicates:
    print("\nИмя:", group["name"])
    print("Одинаковый размер:", group["same_size"])
    print("Одинаковый SHA-256:", group["same_sha256"])
    print("Одинаковое смещение:", group["same_offset"])
    for r in group["entries"]:
        print(
            f"  index={r['index']} offset={r['offset']} "
            f"size={r['size']} sha256={r['sha256']}"
        )

print("\nОшибки:", errors[:10])
print("Отчёт:", out)
