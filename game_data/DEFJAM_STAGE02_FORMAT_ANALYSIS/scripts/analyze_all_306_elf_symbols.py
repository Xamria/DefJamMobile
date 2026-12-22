import json, struct, csv
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
DATA = json.loads((BASE / "evidence/DEEP_ORD_ORL_ANALYSIS.json").read_text())

def unpack(d):
    if d[:2] != b"\x10\xfb":
        raise ValueError("Not RefPack")
    expected = int.from_bytes(d[2:5], "big")
    src, out, ended = 5, bytearray(), False

    def literal(n):
        nonlocal src
        if src+n > len(d):
            raise ValueError("Truncated literal")
        out.extend(d[src:src+n])
        src += n
        if len(out) > expected:
            raise ValueError("Output overflow")

    while src < len(d):
        c = d[src]
        src += 1
        if c < 0x80:
            if src+1 > len(d): raise ValueError("Short command")
            b = d[src]; src += 1
            nl, n = c&3, ((c&0x1c)>>2)+3
            dist = (((c&0x60)<<3)|b)+1
        elif c < 0xc0:
            if src+2 > len(d): raise ValueError("Medium command")
            b1,b2 = d[src:src+2]; src += 2
            nl, n = (b1>>6)&3, (c&0x3f)+4
            dist = (((b1&0x3f)<<8)|b2)+1
        elif c < 0xe0:
            if src+3 > len(d): raise ValueError("Long command")
            b1,b2,b3 = d[src:src+3]; src += 3
            nl = c&3
            n = (((c&0x0c)<<6)|b3)+5
            dist = (((c&0x10)<<12)|(b1<<8)|b2)+1
        elif c < 0xfc:
            literal((c&0x1f)*4+4)
            continue
        else:
            literal(c&3)
            ended = True
            break

        literal(nl)
        if dist > len(out) or len(out)+n > expected:
            raise ValueError("Invalid back-reference")
        for _ in range(n):
            out.append(out[-dist])

    if not ended or len(out) != expected:
        raise ValueError("Invalid decoded size or missing end marker")
    return bytes(out)

def cstr(buf, off):
    if off >= len(buf): return ""
    end = buf.find(b"\0", off)
    if end < 0: return ""
    return buf[off:end].decode("utf-8", "replace")

groups = {}
for f in DATA["file_details"]:
    if f["ext"] in (".ord", ".orl"):
        key = (str(Path(f["path"]).parent), f["stem"])
        groups.setdefault(key, {})[f["ext"]] = f["path"]

summary = Counter()
symbol_names = Counter()
symbol_types = Counter()
bindings = Counter()
rel_types = Counter()
rel_symbol_names = Counter()
objects = []
errors = []
all_symbols = []
all_relocs = []

for key,g in sorted(groups.items()):
    if ".ord" not in g or ".orl" not in g:
        continue
    try:
        a = (ROOT/g[".ord"]).read_bytes()
        b = (ROOT/g[".orl"]).read_bytes()
        if a.startswith(b"\x10\xfb"):
            a, b = unpack(a), unpack(b)
        elf = a+b

        h = struct.unpack_from("<16sHHIIIIIHHHHHH", elf, 0)
        _, etype, machine, version, entry, phoff, shoff, flags, ehsize, phentsize, phnum, shentsize, shnum, shstrndx = h

        sections = []
        for i in range(shnum):
            sh = struct.unpack_from("<IIIIIIIIII", elf, shoff+i*40)
            sections.append({
                "nameoff":sh[0], "type":sh[1], "offset":sh[4],
                "size":sh[5], "link":sh[6], "info":sh[7],
                "entsize":sh[9]
            })

        shstr = sections[shstrndx]
        shnames = elf[shstr["offset"]:shstr["offset"]+shstr["size"]]
        for s in sections:
            s["name"] = cstr(shnames, s["nameoff"])
        byname = {s["name"]:s for s in sections}

        data_sec = byname[".data"]
        sym_sec = byname[".symtab"]
        rel_sec = byname[".rel.data"]
        str_sec = sections[sym_sec["link"]]
        strtab = elf[str_sec["offset"]:str_sec["offset"]+str_sec["size"]]

        symbols = []
        for off in range(sym_sec["offset"], sym_sec["offset"]+sym_sec["size"], 16):
            no, value, size, info, other, shndx = struct.unpack_from("<IIIBBH", elf, off)
            name = cstr(strtab, no)
            typ, bind = info&15, info>>4
            symbols.append({
                "name":name, "value":value, "size":size,
                "type":typ, "binding":bind, "section":shndx
            })
            symbol_types[typ] += 1
            bindings[bind] += 1
            if name:
                symbol_names[name] += 1
            all_symbols.append({
                "path":key[0], "object":key[1],
                "name":name, "value":value, "size":size,
                "type":typ, "binding":bind, "section":shndx
            })

        rels = []
        invalid_targets = 0
        invalid_symbols = 0
        for off in range(rel_sec["offset"], rel_sec["offset"]+rel_sec["size"], 8):
            roff, rinfo = struct.unpack_from("<II", elf, off)
            symidx, rtype = rinfo>>8, rinfo&255
            name = symbols[symidx]["name"] if symidx < len(symbols) else ""
            if symidx >= len(symbols):
                invalid_symbols += 1
            if roff+4 > data_sec["size"]:
                invalid_targets += 1
            rel_types[rtype] += 1
            rel_symbol_names[name or "<EMPTY>"] += 1
            rels.append((roff, symidx, rtype, name))
            all_relocs.append({
                "path":key[0], "object":key[1],
                "offset":roff, "symbol_index":symidx,
                "type":rtype, "symbol":name
            })

        named = [s for s in symbols if s["name"]]
        obj = {
            "path":key[0], "name":key[1],
            "elf_size":len(elf),
            "data_size":data_sec["size"],
            "symbol_count":len(symbols),
            "named_symbol_count":len(named),
            "symbols":symbols,
            "relocation_count":len(rels),
            "relocation_types":dict(Counter(x[2] for x in rels)),
            "invalid_symbol_indices":invalid_symbols,
            "invalid_data_targets":invalid_targets,
            "relocation_offset_min":min((x[0] for x in rels), default=None),
            "relocation_offset_max":max((x[0] for x in rels), default=None)
        }
        objects.append(obj)
        summary["objects_parsed"] += 1
        summary["total_data_bytes"] += data_sec["size"]
        summary["total_symbols"] += len(symbols)
        summary["total_relocations"] += len(rels)
        summary["invalid_symbol_indices"] += invalid_symbols
        summary["invalid_data_targets"] += invalid_targets

    except Exception as e:
        errors.append({"path":key[0],"object":key[1],"error":str(e)})

print("===== ALL OBJECTS SYMBOL / RELOCATION ANALYSIS =====")
print("Objects parsed:", summary["objects_parsed"])
print("Errors:", len(errors))
print("Total .data bytes:", summary["total_data_bytes"])
print("Total symbols:", summary["total_symbols"])
print("Named symbols:", sum(symbol_names.values()))
print("Total relocations:", summary["total_relocations"])
print("Invalid symbol indices:", summary["invalid_symbol_indices"])
print("Relocations outside .data:", summary["invalid_data_targets"])

print("\n===== MOST COMMON SYMBOL NAMES =====")
for name,count in symbol_names.most_common(35):
    print(count, repr(name))

print("\n===== RELOCATION TYPES =====")
print(dict(rel_types))

print("\n===== MOST REFERENCED SYMBOLS =====")
for name,count in rel_symbol_names.most_common(35):
    print(count, repr(name))

print("\n===== SYMBOL TYPES / BINDINGS =====")
print("Types:",dict(symbol_types))
print("Bindings:",dict(bindings))

print("\n===== OBJECTS WITH MOST RELOCATIONS =====")
for o in sorted(objects,key=lambda x:x["relocation_count"],reverse=True)[:20]:
    print(o["path"],o["name"],
          "data:",o["data_size"],
          "symbols:",o["symbol_count"],
          "relocs:",o["relocation_count"])

print("\n===== OBJECTS WITH MOST DATA =====")
for o in sorted(objects,key=lambda x:x["data_size"],reverse=True)[:20]:
    print(o["path"],o["name"],
          "data:",o["data_size"],
          "relocs:",o["relocation_count"])

out = {
    "objects_parsed":summary["objects_parsed"],
    "summary":dict(summary),
    "symbol_name_frequency":symbol_names.most_common(),
    "symbol_type_frequency":dict(symbol_types),
    "binding_frequency":dict(bindings),
    "relocation_type_frequency":dict(rel_types),
    "relocation_symbol_frequency":rel_symbol_names.most_common(),
    "objects":objects,
    "errors":errors
}

dest = BASE/"evidence/ALL_306_ELF_SYMBOL_RELOCATION_ANALYSIS.json"
dest.write_text(json.dumps(out,indent=2),encoding="utf-8")

with (BASE/"evidence/ALL_306_ELF_OBJECTS.csv").open("w",newline="") as f:
    w=csv.writer(f)
    w.writerow(["path","name","elf_size","data_size","symbols","named_symbols",
                "relocations","invalid_symbol_indices","invalid_data_targets"])
    for o in objects:
        w.writerow([o["path"],o["name"],o["elf_size"],o["data_size"],
                    o["symbol_count"],o["named_symbol_count"],
                    o["relocation_count"],o["invalid_symbol_indices"],
                    o["invalid_data_targets"]])

print("\nJSON:",dest)
print("CSV:",BASE/"evidence/ALL_306_ELF_OBJECTS.csv")
