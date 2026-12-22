from pathlib import Path
from collections import Counter, defaultdict
import struct, json

base = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
root = base / "extracted_big_containers"
out = base / "evidence" / "ELF_SHPS_RELATIONSHIPS.json"
report = base / "reports" / "ELF_SHPS_RELATIONSHIPS.md"

targets = {".o", ".ord", ".orl", ".ssh"}

prefixes = defaultdict(Counter)
elf_stats = defaultdict(Counter)
elf_samples = defaultdict(list)
shps_samples = []
files = defaultdict(dict)
errors = []

def read_u16(d, off, endian):
    return struct.unpack_from(endian + "H", d, off)[0]

def read_u32(d, off, endian):
    return struct.unpack_from(endian + "I", d, off)[0]

for p in sorted(root.rglob("*")):
    if not p.is_file() or p.suffix.lower() not in targets:
        continue

    ext = p.suffix.lower()
    rel = p.relative_to(root).as_posix()

    try:
        size = p.stat().st_size
        with p.open("rb") as f:
            data = f.read(min(size, 512))

        files[rel.rsplit(".", 1)[0]][ext] = {
            "path": rel,
            "size": size
        }

        prefixes[ext][data[:6].hex()] += 1

        offset = None
        if data.startswith(b"\x7fELF"):
            offset = 0
        elif len(data) >= 10 and data[6:10] == b"\x7fELF":
            offset = 6

        if offset is not None:
            e = data[offset:]
            if len(e) < 52:
                elf_stats[ext]["short_header"] += 1
                continue

            endian = "<" if e[5] == 1 else ">"
            cls = e[4]

            if cls != 1:
                elf_stats[ext]["non_elf32"] += 1
                continue

            etype = read_u16(e, 16, endian)
            machine = read_u16(e, 18, endian)
            version = read_u32(e, 20, endian)
            entry = read_u32(e, 24, endian)
            phoff = read_u32(e, 28, endian)
            shoff = read_u32(e, 32, endian)
            flags = read_u32(e, 36, endian)
            ehsize = read_u16(e, 40, endian)
            phentsize = read_u16(e, 42, endian)
            phnum = read_u16(e, 44, endian)
            shentsize = read_u16(e, 46, endian)
            shnum = read_u16(e, 48, endian)
            shstrndx = read_u16(e, 50, endian)

            payload_size = size - offset

            ph_end = phoff + phentsize * phnum
            sh_end = shoff + shentsize * shnum

            valid_ph = (
                phnum == 0 or
                (phoff >= ehsize and phentsize >= 32 and ph_end <= payload_size)
            )
            valid_sh = (
                shnum == 0 or
                (shoff >= ehsize and shentsize >= 40 and sh_end <= payload_size)
            )

            elf_stats[ext]["elf_found"] += 1
            elf_stats[ext][f"offset_{offset}"] += 1
            elf_stats[ext][f"machine_{machine}"] += 1
            elf_stats[ext][f"type_{etype}"] += 1
            elf_stats[ext]["program_tables_in_bounds" if valid_ph else "program_tables_out_of_bounds"] += 1
            elf_stats[ext]["section_tables_in_bounds" if valid_sh else "section_tables_out_of_bounds"] += 1

            if len(elf_samples[ext]) < 20:
                elf_samples[ext].append({
                    "path": rel,
                    "file_size": size,
                    "elf_offset": offset,
                    "payload_size": payload_size,
                    "class": cls,
                    "endian": endian,
                    "type": etype,
                    "machine": machine,
                    "version": version,
                    "entry": entry,
                    "phoff": phoff,
                    "shoff": shoff,
                    "flags": hex(flags),
                    "ehsize": ehsize,
                    "phentsize": phentsize,
                    "phnum": phnum,
                    "shentsize": shentsize,
                    "shnum": shnum,
                    "shstrndx": shstrndx,
                    "program_table_valid": valid_ph,
                    "section_table_valid": valid_sh
                })

        if ext == ".ssh" and len(shps_samples) < 30:
            pos = data.find(b"SHPS")
            if pos >= 0:
                shps_samples.append({
                    "path": rel,
                    "size": size,
                    "signature_offset": pos,
                    "bytes_after_signature": data[pos:pos+80].hex(" ")
                })

    except Exception as e:
        errors.append({"path": rel, "error": str(e)})

pairs = []
for stem, variants in files.items():
    present = [x for x in (".o", ".ord", ".orl") if x in variants]
    if len(present) >= 2:
        pairs.append({
            "stem": stem,
            "extensions": present,
            "files": {x: variants[x] for x in present}
        })

result = {
    "errors": errors,
    "prefixes": {
        ext: [{"hex": h, "count": n} for h, n in c.most_common(15)]
        for ext, c in prefixes.items()
    },
    "elf_statistics": {ext: dict(c) for ext, c in elf_stats.items()},
    "elf_samples": dict(elf_samples),
    "object_resource_pairs": pairs,
    "object_pair_count": len(pairs),
    "shps_samples": shps_samples
}

out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")

lines = [
    "# ELF и SHPS: проверка структуры и связей",
    "",
    f"Ошибок: {len(errors)}",
    f"Совпадающих наборов .o/.ord/.orl: {len(pairs)}",
    "",
    "## Статистика ELF"
]

for ext, c in elf_stats.items():
    lines.append(f"### {ext}")
    for k, v in c.items():
        lines.append(f"- {k}: {v}")

for ext, samples in elf_samples.items():
    lines += ["", f"## Примеры ELF {ext}"]
    for x in samples[:10]:
        lines.append(
            f"- `{x['path']}`: offset={x['elf_offset']}, "
            f"machine={x['machine']}, type={x['type']}, "
            f"sections={x['shnum']}, "
            f"section_table_valid={x['section_table_valid']}"
        )

lines += ["", "## Совпадающие объектные ресурсы"]
for x in pairs[:200]:
    lines.append(f"- `{x['stem']}`: {', '.join(x['extensions'])}")

lines += ["", "## Примеры SHPS"]
for x in shps_samples:
    lines.append(
        f"- `{x['path']}` ({x['size']} байт), "
        f"SHPS offset={x['signature_offset']}: "
        f"`{x['bytes_after_signature']}`"
    )

report.write_text("\n".join(lines) + "\n", encoding="utf-8")

print("===== ELF И SHPS =====")
print("Ошибок:", len(errors))
print("Наборов .o/.ord/.orl:", len(pairs))

for ext, c in elf_stats.items():
    print("\n", ext)
    for k, v in c.items():
        print(" ", k, "=", v)

print("\nСовпадающие объектные ресурсы:")
for x in pairs[:25]:
    print(" ", x["stem"], ":", ",".join(x["extensions"]))

print("\nПервые SHPS:")
for x in shps_samples[:5]:
    print(" ", x["path"], x["bytes_after_signature"])

print("\nJSON:", out)
print("Отчёт:", report)
