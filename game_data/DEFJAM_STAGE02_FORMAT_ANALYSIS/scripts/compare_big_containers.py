from pathlib import Path
import struct, json

root = Path.home() / "storage/shared/Download/Def.Jam.Fight.for.NY_PS2"
out = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"

files = [
    "MOTION/WRES_ALL.VIV",
    "AUDIO/MUSIC0.VIV",
    "SCREENS/SCREENS.VIV",
    "ASSETS/EISC.VIV",
]

def u32(d, p, endian=">"):
    if p < 0 or p + 4 > len(d):
        raise ValueError(f"Чтение за границами: {p}")
    return struct.unpack(endian + "I", d[p:p+4])[0]

results = []

for rel in files:
    path = root / rel
    d = path.read_bytes()
    count = u32(d, 8)
    pos = 24
    records = []
    errors = []

    try:
        first_offset = u32(d, 16)
        first_size = u32(d, 20)

        for i in range(count):
            end = d.find(b"\0", pos)
            if end < 0:
                errors.append(f"Запись {i}: нет NUL у имени")
                break

            name = d[pos:end].decode("ascii", "replace")

            if i == 0:
                offset, size = first_offset, first_size
            else:
                offset = u32(d, pos - 8)
                size = u32(d, pos - 4)

            finish = offset + size
            records.append({
                "index": i,
                "name": name,
                "offset": offset,
                "size": size,
                "end": finish,
                "inside": finish <= len(d)
            })
            if finish > len(d):
                errors.append(f"{name}: конец {finish} за пределами {len(d)}")

            pos = end + 9

    except Exception as e:
        errors.append(str(e))

    overlaps = []
    for a, b in zip(records, records[1:]):
        if b["offset"] < a["end"]:
            overlaps.append([a["name"], b["name"]])

    result = {
        "file": rel,
        "magic": d[:4].decode("ascii", "replace"),
        "size": len(d),
        "size_le": u32(d, 4, "<"),
        "size_be": u32(d, 4, ">"),
        "count_be": count,
        "field_0c_be": u32(d, 12),
        "first_offset": first_offset,
        "first_size": first_size,
        "parsed": len(records),
        "count_matches": len(records) == count,
        "all_inside": all(r["inside"] for r in records),
        "monotonic": all(
            records[i+1]["offset"] >= records[i]["offset"]
            for i in range(len(records)-1)
        ),
        "overlaps": overlaps,
        "errors": errors,
        "first_records": records[:3],
        "last_record": records[-1] if records else None
    }
    results.append(result)

(out / "evidence" / "BIG_CONTAINER_COMPARISON.json").write_text(
    json.dumps(results, indent=2, ensure_ascii=False) + "\n"
)

for r in results:
    print("\n===", r["file"], "===")
    for k in ("magic", "size", "size_le", "count_be", "field_0c_be",
              "first_offset", "first_size", "parsed", "count_matches",
              "all_inside", "monotonic"):
        print(f"{k}: {r[k]}")
    print("Пересечений:", len(r["overlaps"]))
    print("Ошибки:", r["errors"][:3])
    print("Первые записи:")
    for x in r["first_records"]:
        print(" ", x)
    print("Последняя:", r["last_record"])

print("\nПолный отчёт: evidence/BIG_CONTAINER_COMPARISON.json")
