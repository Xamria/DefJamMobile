import os, json, struct, hashlib
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path(os.environ["BASE"])
ROOT = BASE / "extracted_big_containers"
OUT = BASE / "evidence"
REPORT = BASE / "reports"

def read_cstr(b, n):
    if n >= len(b):
        return ""
    e = b.find(b"\0", n)
    return b[n:e if e >= 0 else len(b)].decode("utf-8", "replace")

def parse(p):
    d = p.read_bytes()
    if d[:7] != b"\x7fELF\x01\x01\x01":
        return None
    h = struct.unpack_from("<HHIIIIIHHHHHH", d, 16)
    typ, machine, ver, entry, phoff, shoff, flags, ehsize, phe, phn, she, shn, shstr = h
    ss = []
    for i in range(shn):
        x = struct.unpack_from("<IIIIIIIIII", d, shoff + i*she)
        ss.append(dict(nameoff=x[0], type=x[1], offset=x[4],
                       size=x[5], link=x[6], info=x[7], entsize=x[9]))
    st = ss[shstr]
    names = d[st["offset"]:st["offset"]+st["size"]]
    for s in ss:
        s["name"] = read_cstr(names, s["nameoff"])
    byname = {s["name"]:s for s in ss}

    symsec = byname[".symtab"]
    strsec = ss[symsec["link"]]
    strings = d[strsec["offset"]:strsec["offset"]+strsec["size"]]
    raw = d[symsec["offset"]:symsec["offset"]+symsec["size"]]
    ent = symsec["entsize"] or 16
    syms = []
    for off in range(0, len(raw)-15, ent):
        no, val, size, info, other, ndx = struct.unpack_from("<IIIBBH", raw, off)
        syms.append(dict(name=read_cstr(strings,no), value=val, size=size,
                         bind=info>>4, type=info&15, section=ndx))

    data_sec = byname.get(".data")
    relsec = byname.get(".rel.data")
    relocs = []
    if data_sec and relsec:
        rr = d[relsec["offset"]:relsec["offset"]+relsec["size"]]
        re = relsec["entsize"] or 8
        data = d[data_sec["offset"]:data_sec["offset"]+data_sec["size"]]
        for off in range(0, len(rr)-7, re):
            ro, info = struct.unpack_from("<II", rr, off)
            si, rt = info >> 8, info & 255
            sym = syms[si] if si < len(syms) else None
            addend = struct.unpack_from("<I", data, ro)[0] if ro+4 <= len(data) else None
            relocs.append(dict(offset=ro, type=rt, symbol_index=si,
                               symbol=sym["name"] if sym else None,
                               symbol_value=sym["value"] if sym else None,
                               symbol_section=sym["section"] if sym else None,
                               addend=addend))
    return dict(path=p.relative_to(ROOT).as_posix(), size=len(d),
                data_size=data_sec["size"] if data_sec else 0,
                symbols=syms, relocations=relocs)

objects, errors = [], []
for p in ROOT.rglob("*.o"):
    try:
        x = parse(p)
        if x:
            objects.append(x)
    except Exception as e:
        errors.append({"path":str(p),"error":str(e)})

refs = Counter()
ref_by_file = defaultdict(Counter)
rel_types = Counter()
unresolved = 0
bad_targets = 0
samples = []

for obj in objects:
    for r in obj["relocations"]:
        rel_types[r["type"]] += 1
        if r["symbol"] is None:
            unresolved += 1
        else:
            refs[r["symbol"]] += 1
            ref_by_file[obj["path"]][r["symbol"]] += 1
        if r["addend"] is None:
            bad_targets += 1
        if len(samples) < 100:
            samples.append({"file":obj["path"], **r})

file_summaries = []
for obj in objects:
    file_summaries.append({
        "path":obj["path"], "data_size":obj["data_size"],
        "symbol_count":len(obj["symbols"]),
        "named_symbols":[s for s in obj["symbols"] if s["name"]],
        "relocation_count":len(obj["relocations"]),
        "top_references":ref_by_file[obj["path"]].most_common(12)
    })

# Исследование префиксов .ord/.orl
pair_index = defaultdict(dict)
for p in ROOT.rglob("*"):
    if p.is_file() and p.suffix.lower() in (".ord",".orl"):
        try:
            d=p.read_bytes()
            pair_index[(p.parent.as_posix(),p.stem)][p.suffix.lower()]=d
        except Exception as e:
            errors.append({"path":str(p),"error":str(e)})

pairs=[]
prefixes={"ord":Counter(),"orl":Counter()}
for (parent,stem),v in pair_index.items():
    if ".ord" not in v or ".orl" not in v:
        continue
    row={"name":stem,"directory":parent}
    for ext,key in ((".ord","ord"),(".orl","orl")):
        d=v[ext]
        prefixes[key][d[:8].hex()] += 1
        row[key]={
            "size":len(d),
            "prefix":d[:64].hex(),
            "words_le":[struct.unpack_from("<I",d,i)[0] for i in range(0,min(32,len(d)-3),4)],
            "words_be":[struct.unpack_from(">I",d,i)[0] for i in range(0,min(32,len(d)-3),4)],
            "sha256":hashlib.sha256(d).hexdigest()
        }
    pairs.append(row)

result={
    "objects_parsed":len(objects),
    "errors":errors,
    "relocation_count":sum(len(x["relocations"]) for x in objects),
    "relocation_types":dict(rel_types),
    "unresolved_symbol_indices":unresolved,
    "relocations_without_valid_data_target":bad_targets,
    "most_referenced_symbols":refs.most_common(100),
    "object_summaries":file_summaries,
    "relocation_samples":samples,
    "ord_orl_pairs":len(pairs),
    "ord_common_prefixes":prefixes["ord"].most_common(30),
    "orl_common_prefixes":prefixes["orl"].most_common(30),
    "ord_orl_samples":pairs[:20]
}

(OUT/"ELF_RELOCATION_MAP.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
lines=[
 "# ELF relocation map",
 f"- Objects parsed: {len(objects)}",
 f"- Relocations: {result['relocation_count']}",
 f"- Relocation types: {dict(rel_types)}",
 f"- Invalid symbol indices: {unresolved}",
 f"- Relocations outside .data: {bad_targets}",
 "",
 "## Most referenced symbols"
]
for name,n in refs.most_common(70):
    lines.append(f"- `{name}`: {n}")
lines += ["","## Object summaries"]
for x in file_summaries:
    lines.append(f"- `{x['path']}`: data={x['data_size']}, symbols={x['symbol_count']}, relocations={x['relocation_count']}")
lines += ["","## ORD prefixes",str(result["ord_common_prefixes"]),
          "","## ORL prefixes",str(result["orl_common_prefixes"])]
(REPORT/"ELF_RELOCATION_MAP.md").write_text("\n".join(lines),encoding="utf-8")

print("===== КАРТА ELF-РЕЛОКАЦИЙ =====")
for k in ("objects_parsed","relocation_count","relocation_types",
          "unresolved_symbol_indices","relocations_without_valid_data_target",
          "ord_orl_pairs"):
    print(k+":",result[k])
print("\nНаиболее используемые символы:")
for x in result["most_referenced_symbols"][:30]:
    print(x)
print("\nПрефиксы ORD:",result["ord_common_prefixes"][:12])
print("Префиксы ORL:",result["orl_common_prefixes"][:12])
print("\nJSON:",OUT/"ELF_RELOCATION_MAP.json")
print("Отчёт:",REPORT/"ELF_RELOCATION_MAP.md")
