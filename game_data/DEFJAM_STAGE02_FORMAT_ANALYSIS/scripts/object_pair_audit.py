from pathlib import Path
from collections import Counter
import hashlib, json, struct

base = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
root = base / "extracted_big_containers"
out = base / "evidence" / "OBJECT_PAIR_AUDIT.json"
report = base / "reports" / "OBJECT_PAIR_AUDIT.md"

def sha256(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def inspect_elf(p, offset):
    size = p.stat().st_size
    with p.open("rb") as f:
        f.seek(offset)
        d = f.read(64)

    result = {"offset": offset, "valid": False}
    if len(d) < 52 or d[:4] != b"\x7fELF":
        result["reason"] = "signature_or_header_missing"
        return result

    cls, encoding, version = d[4], d[5], d[6]
    if cls not in (1, 2) or encoding not in (1, 2) or version != 1:
        result["reason"] = "invalid_ident"
        return result

    endian = "<" if encoding == 1 else ">"
    try:
        etype, machine = struct.unpack_from(endian+"HH", d, 16)
        ehsize = struct.unpack_from(endian+"H", d, 40)[0]
        phentsize, phnum = struct.unpack_from(endian+"HH", d, 42)
        shentsize, shnum = struct.unpack_from(endian+"HH", d, 46)
    except struct.error:
        result["reason"] = "truncated_header"
        return result

    payload = size - offset
    valid = ehsize >= 52 and ehsize <= payload

    result.update({
        "class": cls,
        "encoding": encoding,
        "type": etype,
        "machine": machine,
        "header_size": ehsize,
        "program_count": phnum,
        "section_count": shnum,
        "valid": valid
    })
    if not valid:
        result["reason"] = "invalid_header_size"

    return result

# Индекс файлов по имени без расширения
index = {}
for p in root.rglob("*"):
    if p.is_file() and p.suffix.lower() in (".ord", ".orl", ".o"):
        key = p.relative_to(root).with_suffix("").as_posix()
        index.setdefault(key, {})[p.suffix.lower()] = p

pairs = []
pair_hash_equal = 0
pair_size_equal = 0
pair_samples = []

for key, variants in sorted(index.items()):
    if ".ord" not in variants or ".orl" not in variants:
        continue

    a, b = variants[".ord"], variants[".orl"]
    sa, sb = a.stat().st_size, b.stat().st_size
    ha, hb = sha256(a), sha256(b)

    same_size = sa == sb
    same_hash = ha == hb
    pair_size_equal += same_size
    pair_hash_equal += same_hash

    with a.open("rb") as f:
        ah = f.read(128)
    with b.open("rb") as f:
        bh = f.read(128)

    item = {
        "name": key,
        "ord_size": sa,
        "orl_size": sb,
        "ord_sha256": ha,
        "orl_sha256": hb,
        "same_size": same_size,
        "same_hash": same_hash,
        "ord_header": ah.hex(" "),
        "orl_header": bh.hex(" "),
        "ord_prefix": ah[:6].hex(),
        "orl_prefix": bh[:6].hex()
    }
    pairs.append(item)

    if len(pair_samples) < 30:
        pair_samples.append(item)

elf_results = []
for ext in (".o", ".ord"):
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.suffix.lower() != ext:
            continue

        with p.open("rb") as f:
            first = f.read(16)

        offsets = []
        if first.startswith(b"\x7fELF"):
            offsets.append(0)
        if first[6:10] == b"\x7fELF":
            offsets.append(6)

        for offset in offsets:
            result = inspect_elf(p, offset)
            result["path"] = p.relative_to(root).as_posix()
            elf_results.append(result)

valid_elf = [x for x in elf_results if x["valid"]]
invalid_elf = [x for x in elf_results if not x["valid"]]

result = {
    "pair_count": len(pairs),
    "pairs_same_size": pair_size_equal,
    "pairs_same_sha256": pair_hash_equal,
    "pair_samples": pair_samples,
    "elf_candidates": len(elf_results),
    "valid_elf_headers": len(valid_elf),
    "invalid_elf_candidates": len(invalid_elf),
    "valid_elf_samples": valid_elf[:50],
    "invalid_elf_samples": invalid_elf[:30]
}

out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")

lines = [
    "# Аудит объектных пар",
    "",
    f"Пар .ord/.orl: {len(pairs)}",
    f"Совпадают по размеру: {pair_size_equal}",
    f"Совпадают по SHA-256: {pair_hash_equal}",
    "",
    "## Проверка ELF",
    f"- Кандидатов: {len(elf_results)}",
    f"- Корректных заголовков: {len(valid_elf)}",
    f"- Некорректных кандидатов: {len(invalid_elf)}",
    "",
    "## Примеры пар"
]

for x in pair_samples:
    lines.append(
        f"- `{x['name']}`: .ord={x['ord_size']}, "
        f".orl={x['orl_size']}, same_hash={x['same_hash']}"
    )

lines += ["", "## Примеры корректных ELF"]
for x in valid_elf[:30]:
    lines.append(
        f"- `{x['path']}` offset={x['offset']}, "
        f"machine={x['machine']}, type={x['type']}"
    )

report.write_text("\n".join(lines) + "\n", encoding="utf-8")

print("===== АУДИТ ОБЪЕКТНЫХ ПАР =====")
print("Пар .ord/.orl:", len(pairs))
print("Одинаковый размер:", pair_size_equal)
print("Одинаковый SHA-256:", pair_hash_equal)
print("Кандидатов ELF:", len(elf_results))
print("Корректных ELF-заголовков:", len(valid_elf))
print("Некорректных кандидатов:", len(invalid_elf))

print("\nПервые 20 пар:")
for x in pairs[:20]:
    print(
        x["name"],
        "ord=", x["ord_size"],
        "orl=", x["orl_size"],
        "same_hash=", x["same_hash"]
    )

print("\nКорректные ELF:")
for x in valid_elf[:15]:
    print(x)

print("\nJSON:", out)
print("Отчёт:", report)
