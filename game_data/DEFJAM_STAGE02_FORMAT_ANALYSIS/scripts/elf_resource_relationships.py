import os, json, struct, hashlib
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path(os.environ["BASE"])
ROOT = BASE / "extracted_big_containers"
OUT = BASE / "evidence"
REPORT = BASE / "reports"

def cstr(b, n):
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
    sections = []
    for i in range(shn):
        x = struct.unpack_from("<IIIIIIIIII", d, shoff+i*she)
        sections.append(dict(nameoff=x[0],type=x[1],offset=x[4],
                             size=x[5],link=x[6],entsize=x[9]))
    ns = sections[shstr]
    names = d[ns["offset"]:ns["offset"]+ns["size"]]
    for s in sections:
        s["name"] = cstr(names,s["nameoff"])
    byname = {s["name"]:s for s in sections}

    st = byname[".symtab"]
    strings_sec = sections[st["link"]]
    strings = d[strings_sec["offset"]:strings_sec["offset"]+strings_sec["size"]]
    raw = d[st["offset"]:st["offset"]+st["size"]]
    ent = st["entsize"] or 16
    syms = []
    for off in range(0,len(raw)-15,ent):
        no,val,size,info,other,ndx = struct.unpack_from("<IIIBBH",raw,off)
        syms.append(dict(index=off//ent,name=cstr(strings,no),value=val,
                         size=size,binding=info>>4,type=info&15,section=ndx))

    ds = byname[".data"]
    data = d[ds["offset"]:ds["offset"]+ds["size"]]
    rs = byname[".rel.data"]
    rr = d[rs["offset"]:rs["offset"]+rs["size"]]
    re = rs["entsize"] or 8
    relocs = []
    for off in range(0,len(rr)-7,re):
        ro,info = struct.unpack_from("<II",rr,off)
        si,rt = info>>8,info&255
        sym = syms[si] if si < len(syms) else None
        add = struct.unpack_from("<I",data,ro)[0] if ro+4<=len(data) else None
        relocs.append(dict(offset=ro,symbol_index=si,type=rt,
                           symbol=sym["name"] if sym else None,
                           symbol_value=sym["value"] if sym else None,
                           addend=add))
    return dict(path=p.relative_to(ROOT).as_posix(),size=len(d),
                data_size=len(data),data=data, symbols=syms,relocations=relocs)

objects=[]
errors=[]
for p in ROOT.rglob("*.o"):
    try:
        x=parse(p)
        if x: objects.append(x)
    except Exception as e:
        errors.append({"path":str(p),"error":str(e)})

rel_index=Counter()
named_refs=Counter()
object_rows=[]
symbol_categories=Counter()

for x in objects:
    by_index=Counter(r["symbol_index"] for r in x["relocations"])
    rel_index.update(by_index)
    for r in x["relocations"]:
        if r["symbol"]:
            named_refs[r["symbol"]]+=1

    names=[s["name"] for s in x["symbols"] if s["name"]]
    text=" ".join(names).lower()
    categories=[]
    for key,terms in {
        "animation":["animationbank","crowdbank","fepose"],
        "model":["__model","bbox","shapename"],
        "graphics":["eagl","texture","matrix4","viewport","cliptexture"],
        "environment":["branch_env","env"],
        "other":[]
    }.items():
        if any(t in text for t in terms):
            categories.append(key)
            symbol_categories[key]+=1
    object_rows.append({
        "path":x["path"],"data_size":x["data_size"],
        "symbol_count":len(x["symbols"]),
        "named_symbols":names,
        "relocations":len(x["relocations"]),
        "zero_symbol_relocations":by_index[0],
        "nonzero_symbol_relocations":sum(n for i,n in by_index.items() if i!=0),
        "categories":categories,
        "data_sha256":hashlib.sha256(x["data"]).hexdigest()
    })

# Сопоставление ORD/ORL по basename с объектами
obj_by_stem=defaultdict(list)
for x in objects:
    obj_by_stem[Path(x["path"]).stem.lower()].append(x["path"])

pairs=defaultdict(dict)
for p in ROOT.rglob("*"):
    if p.is_file() and p.suffix.lower() in (".ord",".orl"):
        try:
            d=p.read_bytes()
            pairs[(p.parent.as_posix(),p.stem)][p.suffix.lower()]={
                "size":len(d),"sha256":hashlib.sha256(d).hexdigest(),
                "prefix":d[:32].hex(),
                "stem_matches_o":obj_by_stem.get(p.stem.lower(),[])
            }
        except Exception as e:
            errors.append({"path":str(p),"error":str(e)})

pair_rows=[]
for (parent,stem),v in pairs.items():
    if ".ord" in v and ".orl" in v:
        pair_rows.append({
            "name":stem,"directory":parent,
            "ord":v[".ord"],"orl":v[".orl"],
            "same_directory_o":obj_by_stem.get(stem.lower(),[])
        })

# Проверка повторяющихся 16-байтовых блоков в первых 256 байтах
def block_patterns(ext):
    c=Counter()
    samples={}
    for pair in pair_rows:
        d=bytes.fromhex(pair[ext]["prefix"])
        for off in range(0,min(256,len(d))-15,4):
            b=d[off:off+16]
            c[b.hex()]+=1
            samples[b.hex()]=off
    return [{"block":k,"count":n,"sample_offset":samples[k]}
            for k,n in c.most_common(30)]

result={
    "objects":len(objects),
    "errors":errors,
    "relocations_by_symbol_index":dict(rel_index),
    "zero_symbol_relocations":rel_index[0],
    "nonzero_symbol_relocations":sum(n for i,n in rel_index.items() if i!=0),
    "most_referenced_named_symbols":named_refs.most_common(60),
    "object_category_counts":dict(symbol_categories),
    "object_rows":object_rows,
    "ord_orl_pairs":len(pair_rows),
    "pairs_with_same_stem_o_anywhere":sum(bool(x["same_directory_o"]) for x in pair_rows),
    "ord_repeated_blocks":block_patterns("ord"),
    "orl_repeated_blocks":block_patterns("orl"),
    "pair_samples":pair_rows[:30]
}

(OUT/"ELF_RESOURCE_RELATIONSHIPS.json").write_text(
    json.dumps(result,indent=2),encoding="utf-8")
lines=[
 "# ELF resource relationships",
 f"- Objects: {len(objects)}",
 f"- Parse errors: {len(errors)}",
 f"- Zero-symbol relocations: {rel_index[0]}",
 f"- Nonzero-symbol relocations: {result['nonzero_symbol_relocations']}",
 f"- ORD/ORL pairs: {len(pair_rows)}",
 f"- Pairs with same-stem .o anywhere: {result['pairs_with_same_stem_o_anywhere']}",
 "",
 "## Object categories",
 str(dict(symbol_categories)),
 "",
 "## Most referenced named symbols"
]
for n,c in named_refs.most_common(60):
    lines.append(f"- `{n}`: {c}")
lines += ["","## Object files"]
for x in object_rows:
    lines.append(
        f"- `{x['path']}` data={x['data_size']} symbols={x['symbol_count']} "
        f"relocations={x['relocations']} zero={x['zero_symbol_relocations']} "
        f"named={x['nonzero_symbol_relocations']} categories={x['categories']}"
    )
lines += ["","## Repeated ORD blocks",str(result["ord_repeated_blocks"]),
          "","## Repeated ORL blocks",str(result["orl_repeated_blocks"])]
(REPORT/"ELF_RESOURCE_RELATIONSHIPS.md").write_text(
    "\n".join(lines),encoding="utf-8")

print("===== СВЯЗИ ИГРОВЫХ РЕСУРСОВ =====")
for k in ("objects","zero_symbol_relocations","nonzero_symbol_relocations",
          "most_referenced_named_symbols","object_category_counts",
          "ord_orl_pairs","pairs_with_same_stem_o_anywhere"):
    print(k+":",result[k] if k!="most_referenced_named_symbols"
          else result[k][:20])
print("\nПовторяющиеся блоки ORD:")
for x in result["ord_repeated_blocks"][:10]: print(x)
print("\nПовторяющиеся блоки ORL:")
for x in result["orl_repeated_blocks"][:10]: print(x)
print("\nПервые 20 объектов:")
for x in object_rows[:20]:
    print(x["path"],"data=",x["data_size"],"symbols=",x["symbol_count"],
          "relocations=",x["relocations"],"categories=",x["categories"])
print("\nJSON:",OUT/"ELF_RESOURCE_RELATIONSHIPS.json")
print("Отчёт:",REPORT/"ELF_RESOURCE_RELATIONSHIPS.md")
