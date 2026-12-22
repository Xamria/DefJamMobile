from pathlib import Path
import json
import struct

src = Path.home() / "storage/shared/Download/Def.Jam.Fight.for.NY_PS2/ASSETS/V2IP.VIV"
out = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
data = src.read_bytes()

def u32(pos, endian):
    if pos < 0 or pos + 4 > len(data):
        return None
    return struct.unpack(endian + "I", data[pos:pos+4])[0]

def hx(pos, length=16):
    return data[pos:pos+length].hex(" ")

def ascii_preview(b):
    return "".join(chr(x) if 32 <= x < 127 else "." for x in b)

result = {
    "file": str(src),
    "actual_size": len(data),
    "magic": data[:4].decode("ascii", "replace"),
    "header": {
        "size_le": u32(4, "<"),
        "size_be": u32(4, ">"),
        "count_le": u32(8, "<"),
        "count_be": u32(8, ">"),
        "field_0c_be": u32(12, ">"),
        "field_10_be": u32(16, ">"),
        "field_14_be": u32(20, ">"),
    },
    "candidate_names": [],
    "candidate_first_payload": {}
}

# Ищем именно имена V2IP_..., не захватывая предыдущий байт числового поля.
pos = 0
while len(result["candidate_names"]) < 30:
    pos = data.find(b"V2IP_", pos)
    if pos < 0:
        break
    end = data.find(b"\x00", pos)
    if end < 0:
        break
    name = data[pos:end].decode("ascii", "replace")
    entry = {
        "name_offset": pos,
        "name": name,
        "previous_16_bytes": hx(max(0, pos-16), min(16, pos)),
        "next_16_bytes": hx(end+1, 16),
        "words_before_be": [
            u32(pos-12, ">"), u32(pos-8, ">"), u32(pos-4, ">")
        ],
        "words_before_le": [
            u32(pos-12, "<"), u32(pos-8, "<"), u32(pos-4, "<")
        ],
        "next_words_be": [u32(end+1, ">"), u32(end+5, ">")]
    }
    result["candidate_names"].append(entry)
    pos = end + 1

# Проверяем предполагаемое начало первого payload из заголовка.
first_offset = result["header"]["field_10_be"]
first_size = result["header"]["field_14_be"]

if first_offset is not None and first_offset < len(data):
    payload_end = first_offset + first_size
    result["candidate_first_payload"] = {
        "offset": first_offset,
        "size": first_size,
        "end_offset": payload_end,
        "inside_file": payload_end <= len(data),
        "first_64_bytes_hex": hx(first_offset, 64),
        "first_64_bytes_ascii": ascii_preview(data[first_offset:first_offset+64]),
        "last_32_bytes_hex": hx(max(first_offset, payload_end-32), 32)
            if payload_end <= len(data) else None,
        "next_32_bytes_after_candidate": hx(payload_end, 32)
            if payload_end < len(data) else None
    }

json_path = out / "evidence" / "V2IP_RECORD_INSPECTION.json"
txt_path = out / "reports" / "V2IP_RECORD_INSPECTION.txt"

json_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")

lines = [
    "V2IP.VIV — RECORD INSPECTION",
    f"Размер файла: {len(data)}",
    f"Заголовок: {result['header']}",
    "",
    "Кандидаты имён:"
]
for item in result["candidate_names"]:
    lines += [
        f"\nИмя: {item['name']}",
        f"Смещение имени: 0x{item['name_offset']:X} ({item['name_offset']})",
        f"До имени: {item['previous_16_bytes']}",
        f"Слова до имени BE: {item['words_before_be']}",
        f"После имени: {item['next_16_bytes']}",
        f"Следующие слова BE: {item['next_words_be']}"
    ]

lines += [
    "",
    "Проверка первого payload:",
    json.dumps(result["candidate_first_payload"], indent=2, ensure_ascii=False)
]
txt_path.write_text("\n".join(lines) + "\n")

print("=== V2IP.VIV ===")
print("Размер:", len(data))
print("Заголовок:", result["header"])
print("Найдено имён:", len(result["candidate_names"]))
for item in result["candidate_names"][:12]:
    print(f"\n0x{item['name_offset']:X}  {item['name']}")
    print("  BE до имени:", item["words_before_be"])
    print("  После имени:", item["next_16_bytes"])
print("\n=== ПЕРВЫЙ PAYLOAD ===")
print(json.dumps(result["candidate_first_payload"], indent=2, ensure_ascii=False))
print("\nПолный результат сохранён:")
print(txt_path)
print(json_path)
