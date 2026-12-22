import os, json, struct, hashlib
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path(os.environ.get("BASE", str(Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS")))
ROOT = BASE / "extracted_big_containers"
OUT = BASE / "evidence"
REPORT = BASE / "reports"
OUT.mkdir(exist_ok=True)
REPORT.mkdir(exist_ok=True)

def check_elf(data, off):
    r = {"offset": off, "valid": False, "errors": []}
    if len(data) < off + 52 or data[off:off+4] != b"\x7fELF":
        return None
    try:
        ident = data[off:off+16]
        cls, enc, ver = ident[4], ident[5], ident[6]
        if cls != 1 or enc != 1 or ver != 1:
            r["errors"].append("unsupported_ident")
            return r

        vals = struct.unpack_from("<HHIIIIIHHHHHH", data, off+16)
        typ, machine, version, entry, phoff, shoff, flags, ehsize, phentsize, phnum, shentsize, shnum, shstrndx = vals
        r.update(type=typ, machine=machine, header_size=ehsize,
                 section_count=shnum, section_offset=shoff,
                 section_entry_size=shentsize, section_name_index=shstrndx,
                 program_count=phnum)

        if ehsize != 52:
            r["errors"].append("bad_header_size")
        if version != 1:
            r["errors"].append("bad_elf_version")
        if machine != 8:
            r["errors"].append("not_mips")
        if typ not in (1, 2, 3):
            r["errors"].append("unknown_elf_type")
        if shnum == 0 or shentsize < 40:
            r["errors"].append("missing_or_invalid_section_table")
            return r
        if shoff < 52 or shoff + shentsize * shnum > len(data) - off:
            r["errors"].append("section_table_out_of_bounds")
            return r
        if phnum and (phentsize < 32 or phoff + phentsize * phnum > len(data) - off):
            r["errors"].append("program_table_out_of_bounds")
            return r
        if shstrndx >= shnum:
            r["errors"].append("bad_section_name_index")
            return r

        sections = []
        for i in range(shnum):
            p = off + shoff + i * shentsize
            name, stype, sflags, addr, soff, ssize, link, info, align, entsize = struct.unpack_from("<IIIIIIIIII", data, p)
            if stype != 8 and soff + ssize > len(data) - off:
                r["errors"].append(f"section_{i}_out_of_bounds")
            if align and (align & (align - 1)):
                r["errors"].append(f"section_{i}_bad_alignment")
            sections.append((name, stype, soff, ssize, link, info, entsize))

        names = sections[shstrndx]
        if names[1] != 3 or names[2] + names[3] > len(data) - off:
            r["errors"].append("invalid_section_name_table")
            return r

        strtab = data[off + names[2]:off + names[2] + names[3]]
        section_names = []
        for i, s in enumerate(sections):
            n = s[0]
            if n >= len(strtab):
                r["errors"].append(f"section_{i}_bad_name_offset")
                section_names.append("?")
            else:
                end = strtab.find(b"\0", n)
                if end < 0:
                    r["errors"].append(f"section_{i}_unterminated_name")
                    section_names.append("?")
                else:
                    section_names.append(strtab[n:end].decode("ascii", "replace"))

        r["sections"] = section_names
        r["valid"] = len(r["errors"]) == 0
        return r
    except Exception as e:
        r["errors"].append("parse_error:" + str(e))
        return r

files = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix.lower() in (".o", ".ord", ".orl")]
elf_results = []
pair_index = defaultdict(dict)
formats = defaultdict(Counter)
errors = 0

for p in files:
    rel = p.relative_to(ROOT).as_posix()
    ext = p.suffix.lower()
    try:
        data = p.read_bytes()
        pair_index[(p.parent.as_posix(), p.stem)][ext] = {
            "path": rel, "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "prefix": data[:16].hex()
        }
        candidates = []
        for off in (0, 6):
            result = check_elf(data, off)
            if result:
                result["path"] = rel
                candidates.append(result)
        for c in candidates:
            elf_results.append(c)
            formats[ext][("valid" if c["valid"] else "invalid", c["offset"], c.get("machine"))] += 1
    except Exception:
        errors += 1

pairs = []
for (parent, stem), entries in pair_index.items():
    if ".ord" in entries and ".orl" in entries:
        a, b = entries[".ord"], entries[".orl"]
        pairs.append({
            "name": stem, "directory": parent,
            "ord_size": a["size"], "orl_size": b["size"],
            "ord_sha256": a["sha256"], "orl_sha256": b["sha256"],
            "same_hash": a["sha256"] == b["sha256"],
            "ord_prefix": a["prefix"], "orl_prefix": b["prefix"]
        })

valid = [x for x in elf_results if x["valid"]]
invalid = [x for x in elf_results if not x["valid"]]
section_sets = Counter(tuple(x.get("sections", [])) for x in valid)
summary = {
    "files_scanned": len(files),
    "read_errors": errors,
    "elf_candidates": len(elf_results),
    "strict_valid_elf_candidates": len(valid),
    "invalid_elf_candidates": len(invalid),
    "valid_by_extension": dict(Counter(Path(x["path"]).suffix.lower() for x in valid)),
    "valid_by_offset": dict(Counter(x["offset"] for x in valid)),
    "valid_by_machine": dict(Counter(x.get("machine") for x in valid)),
    "valid_by_type": dict(Counter(x.get("type") for x in valid)),
    "common_section_layouts": [
        {"count": n, "sections": list(names)}
        for names, n in section_sets.most_common(15)
    ],
    "ord_orl_pairs": len(pairs),
    "pairs_same_hash": sum(x["same_hash"] for x in pairs),
    "pairs_same_size": sum(x["ord_size"] == x["orl_size"] for x in pairs),
    "pair_prefixes": {
        "ord": dict(Counter(x["ord_prefix"][:8] for x in pairs)),
        "orl": dict(Counter(x["orl_prefix"][:8] for x in pairs))
    },
    "pairs_sample": pairs[:30],
    "valid_elf_sample": valid[:30],
    "invalid_elf_sample": invalid[:20]
}

(OUT / "STRICT_ELF_AND_PAIR_AUDIT.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
lines = [
    "# Strict ELF and .ord/.orl audit",
    f"- Files scanned: {len(files)}",
    f"- Read errors: {errors}",
    f"- ELF candidates: {len(elf_results)}",
    f"- Strictly valid ELF candidates: {len(valid)}",
    f"- Invalid ELF candidates: {len(invalid)}",
    f"- Valid ELF by extension: {summary['valid_by_extension']}",
    f"- Valid ELF by offset: {summary['valid_by_offset']}",
    f"- Valid ELF by type: {summary['valid_by_type']}",
    f"- .ord/.orl pairs: {len(pairs)}",
    f"- Same SHA-256: {summary['pairs_same_hash']}",
    f"- Same size: {summary['pairs_same_size']}",
    "",
    "## Common valid ELF section layouts"
]
for x in summary["common_section_layouts"]:
    lines.append(f"- {x['count']}: {', '.join(x['sections'])}")
lines += ["", "## .ord/.orl prefix patterns"]
lines.append("ORD: " + str(summary["pair_prefixes"]["ord"]))
lines.append("ORL: " + str(summary["pair_prefixes"]["orl"]))
(REPORT / "STRICT_ELF_AND_PAIR_AUDIT.md").write_text("\n".join(lines), encoding="utf-8")

print("===== СТРОГИЙ АУДИТ ЗАВЕРШЁН =====")
for k in ("files_scanned", "read_errors", "elf_candidates",
          "strict_valid_elf_candidates", "invalid_elf_candidates",
          "valid_by_extension", "valid_by_offset", "valid_by_type",
          "ord_orl_pairs", "pairs_same_hash", "pairs_same_size"):
    print(f"{k}: {summary[k]}")
print("Частые секции:")
for x in summary["common_section_layouts"][:8]:
    print(x)
print("JSON:", OUT / "STRICT_ELF_AND_PAIR_AUDIT.json")
print("Отчёт:", REPORT / "STRICT_ELF_AND_PAIR_AUDIT.md")
