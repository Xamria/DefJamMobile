import os, json, struct, hashlib, math
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path(os.environ["BASE"])
ROOT = BASE / "extracted_big_containers"
OUT = BASE / "evidence"
REPORT = BASE / "reports"

def cstr(buf, off):
    if off >= len(buf):
        return ""
    end = buf.find(b"\0", off)
    if end < 0:
        return ""
    return buf[off:end].decode("utf-8", "replace")

def parse_elf(p):
    d = p.read_bytes()
    if d[:7] != b"\x7fELF\x01\x01\x01":
        return None

    h = struct.unpack_from("<HHIIIIIHHHHHH", d, 16)
    typ, machine, version, entry, phoff, shoff, flags, ehsize, phentsize, phnum, shentsize, shnum, shstrndx = h

    sections = []
    for i in range(shnum):
        x = struct.unpack_from("<IIIIIIIIII", d, shoff + i * shentsize)
        sections.append({
            "nameoff": x[0], "type": x[1], "flags": x[2],
            "addr": x[3], "offset": x[4], "size": x[5],
            "link": x[6], "info": x[7], "align": x[8],
            "entsize": x[9]
        })

    shstr = sections[shstrndx]
    names = d[shstr["offset"]:shstr["offset"] + shstr["size"]]
    for s in sections:
        s["name"] = cstr(names, s["nameoff"])

    by_name = {s["name"]: s for s in sections}
    symbols = []
    symtab = by_name.get(".symtab")

    if symtab:
        strsec = sections[symtab["link"]]
        strings = d[strsec["offset"]:strsec["offset"] + strsec["size"]]
        ent = symtab["entsize"] or 16
        raw = d[symtab["offset"]:symtab["offset"] + symtab["size"]]
        for off in range(0, len(raw) - 15, ent):
            name, value, size, info, other, shndx = struct.unpack_from("<IIIBBH", raw, off)
            symbols.append({
                "name": cstr(strings, name), "value": value, "size": size,
                "binding": info >> 4, "type": info & 15, "section_index": shndx
            })

    relocs = []
    relsec = by_name.get(".rel.data")
    if relsec:
        ent = relsec["entsize"] or 8
        raw = d[relsec["offset"]:relsec["offset"] + relsec["size"]]
        for off in range(0, len(raw) - 7, ent):
            roff, info = struct.unpack_from("<II", raw, off)
            relocs.append({
                "offset": roff,
                "symbol_index": info >> 8,
                "type": info & 255
            })

    return {
        "path": p.relative_to(ROOT).as_posix(),
        "file_size": len(d),
        "sections": {s["name"]: s["size"] for s in sections},
        "symbols": symbols,
        "relocations": relocs
    }

elf_files = sorted(ROOT.rglob("*.o"))
elf_data = []
errors = []

for p in elf_files:
    try:
        x = parse_elf(p)
        if x:
            elf_data.append(x)
    except Exception as e:
        errors.append({"path": str(p), "error": str(e)})

symbol_names = Counter()
symbol_types = Counter()
symbol_bindings = Counter()
reloc_types = Counter()
section_sizes = defaultdict(list)
files_with_named_symbols = 0
files_with_relocations = 0
total_symbols = 0
total_relocations = 0

for x in elf_data:
    named = [s for s in x["symbols"] if s["name"]]
    symbol_names.update(s["name"] for s in named)
    symbol_types.update(s["type"] for s in x["symbols"])
    symbol_bindings.update(s["binding"] for s in x["symbols"])
    reloc_types.update(r["type"] for r in x["relocations"])
    total_symbols += len(x["symbols"])
    total_relocations += len(x["relocations"])
    files_with_named_symbols += bool(named)
    files_with_relocations += bool(x["relocations"])
    for name, size in x["sections"].items():
        section_sizes[name].append(size)

# Анализ .ord/.orl
pairs = defaultdict(dict)
for p in ROOT.rglob("*"):
    if p.is_file() and p.suffix.lower() in (".ord", ".orl"):
        try:
            d = p.read_bytes()
            pairs[(p.parent.as_posix(), p.stem)][p.suffix.lower()] = {
                "size": len(d),
                "prefix": d[:32].hex(),
                "sha256": hashlib.sha256(d).hexdigest(),
                "first4": d[:4].hex(),
                "first8": d[:8].hex()
            }
        except Exception as e:
            errors.append({"path": str(p), "error": str(e)})

pair_rows = []
for (parent, stem), v in pairs.items():
    if ".ord" in v and ".orl" in v:
        pair_rows.append({
            "name": stem,
            "directory": parent,
            "ord": v[".ord"],
            "orl": v[".orl"]
        })

def size_stats(ext):
    vals = []
    for x in pair_rows:
        vals.append(x[ext]["size"])
    if not vals:
        return {}
    vals.sort()
    return {
        "count": len(vals), "min": vals[0],
        "median": vals[len(vals)//2], "max": vals[-1]
    }

result = {
    "elf_files_parsed": len(elf_data),
    "parse_errors": errors,
    "total_symbols": total_symbols,
    "files_with_named_symbols": files_with_named_symbols,
    "named_symbol_occurrences": sum(symbol_names.values()),
    "unique_named_symbols": len(symbol_names),
    "common_symbol_names": symbol_names.most_common(100),
    "symbol_type_counts": dict(symbol_types),
    "symbol_binding_counts": dict(symbol_bindings),
    "total_relocations": total_relocations,
    "files_with_relocations": files_with_relocations,
    "relocation_type_counts": dict(reloc_types),
    "section_size_stats": {
        k: {
            "count": len(v), "min": min(v), "max": max(v),
            "total": sum(v)
        } for k, v in section_sizes.items()
    },
    "elf_samples": elf_data[:12],
    "ord_orl_pair_count": len(pair_rows),
    "ord_size_stats": size_stats("ord"),
    "orl_size_stats": size_stats("orl"),
    "ord_prefixes": Counter(x["ord"]["first8"] for x in pair_rows).most_common(30),
    "orl_prefixes": Counter(x["orl"]["first8"] for x in pair_rows).most_common(30),
    "ord_first4": Counter(x["ord"]["first4"] for x in pair_rows).most_common(20),
    "orl_first4": Counter(x["orl"]["first4"] for x in pair_rows).most_common(20),
    "pair_samples": pair_rows[:25]
}

(OUT / "ELF_SYMBOLS_AND_ORD_ORL.json").write_text(
    json.dumps(result, indent=2), encoding="utf-8"
)

lines = [
    "# ELF symbols, relocations and ORD/ORL analysis",
    f"- ELF objects parsed: {len(elf_data)}",
    f"- Parse errors: {len(errors)}",
    f"- Total symbols: {total_symbols}",
    f"- Unique named symbols: {len(symbol_names)}",
    f"- Objects with named symbols: {files_with_named_symbols}",
    f"- Total relocations: {total_relocations}",
    f"- Objects with relocations: {files_with_relocations}",
    f"- Relocation types: {dict(reloc_types)}",
    "",
    "## Most common symbol names"
]
for name, count in symbol_names.most_common(60):
    lines.append(f"- `{name}`: {count}")

lines += ["", "## Section sizes"]
for name, s in result["section_size_stats"].items():
    lines.append(f"- `{name}`: count={s['count']}, min={s['min']}, max={s['max']}, total={s['total']}")

lines += ["", "## ORD/ORL pairs",
          f"- Pairs: {len(pair_rows)}",
          f"- ORD sizes: {result['ord_size_stats']}",
          f"- ORL sizes: {result['orl_size_stats']}",
          f"- ORD prefixes: {result['ord_prefixes']}",
          f"- ORL prefixes: {result['orl_prefixes']}"]

(REPORT / "ELF_SYMBOLS_AND_ORD_ORL.md").write_text(
    "\n".join(lines), encoding="utf-8"
)

print("===== ELF / ORD / ORL АНАЛИЗ =====")
for k in (
    "elf_files_parsed", "total_symbols", "files_with_named_symbols",
    "unique_named_symbols", "total_relocations", "files_with_relocations",
    "symbol_type_counts", "symbol_binding_counts", "relocation_type_counts",
    "ord_orl_pair_count", "ord_size_stats", "orl_size_stats"
):
    print(k + ":", result[k])

print("\nЧастые символы:")
for x in result["common_symbol_names"][:25]:
    print(x)

print("\nРазмеры секций:")
for k, v in result["section_size_stats"].items():
    print(k, v)

print("\nПервые ORD-префиксы:", result["ord_prefixes"][:10])
print("Первые ORL-префиксы:", result["orl_prefixes"][:10])
print("\nJSON:", OUT / "ELF_SYMBOLS_AND_ORD_ORL.json")
print("Отчёт:", REPORT / "ELF_SYMBOLS_AND_ORD_ORL.md")
