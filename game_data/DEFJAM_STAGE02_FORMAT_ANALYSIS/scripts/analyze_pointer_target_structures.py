import json, csv, struct
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
EV = BASE / "evidence"

DATA = json.loads((EV/"DEEP_ORD_ORL_ANALYSIS.json").read_text())

def unpack(d):
    if not d.startswith(b"\x10\xfb"):
        return d
    expected = int.from_bytes(d[2:5], "big")
    src, out, ended = 5, bytearray(), False

    def literal(n):
        nonlocal src
        if src+n > len(d):
            raise ValueError("Truncated literal")
        out.extend(d[src:src+n])
        src += n

    while src < len(d):
        c = d[src]
        src += 1
        if c < 0x80:
            b = d[src]; src += 1
            nl, n = c&3, ((c&0x1c)>>2)+3
            dist = (((c&0x60)<<3)|b)+1
        elif c < 0xc0:
            b1,b2 = d[src:src+2]; src += 2
            nl, n = (b1>>6)&3, (c&0x3f)+4
            dist = (((b1&0x3f)<<8)|b2)+1
        elif c < 0xe0:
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
        raise ValueError("Invalid RefPack output")
    return bytes(out)

groups = {}
for f in DATA["file_details"]:
    if f["ext"] in (".ord", ".orl"):
        key = (str(Path(f["path"]).parent), f["stem"])
        groups.setdefault(key,{})[f["ext"]] = f["path"]

relocs = defaultdict(list)
with (EV/"ALL_RELOCATION_TARGETS.csv").open(newline="") as f:
    for r in csv.DictReader(f):
        key = (r["path"],r["object"])
        relocs[key].append({
            "source":int(r["offset"]),
            "target":int(r["data_word"])
        })

objects = {}
errors = []

for key,g in groups.items():
    if ".ord" not in g or ".orl" not in g:
        continue
    try:
        a = unpack((ROOT/g[".ord"]).read_bytes())
        b = unpack((ROOT/g[".orl"]).read_bytes())
        elf = a+b
        h = struct.unpack_from("<16sHHIIIIIHHHHHH",elf,0)
        shoff,shnum,shstrndx = h[6],h[12],h[13]
        secs = [
            struct.unpack_from("<IIIIIIIIII",elf,shoff+i*40)
            for i in range(shnum)
        ]
        ss = secs[shstrndx]
        names = elf[ss[4]:ss[4]+ss[5]]

        def cstr(buf,off):
            end=buf.find(b"\0",off)
            return buf[off:end if end>=0 else len(buf)].decode("utf-8","replace")

        byname={cstr(names,s[0]):s for s in secs}
        ds=byname[".data"]
        data=elf[ds[4]:ds[4]+ds[5]]
        objects[key]=data
    except Exception as e:
        errors.append({"object":key,"error":str(e)})

target_signatures=defaultdict(Counter)
target_examples=defaultdict(list)
target_object_count=defaultdict(set)
object_target_counts=defaultdict(Counter)
source_contexts=defaultdict(Counter)

for key, entries in relocs.items():
    data=objects.get(key)
    if data is None:
        continue
    for r in entries:
        t=r["target"]
        if t+16 > len(data):
            continue
        sig=data[t:t+16].hex()
        target_signatures[t][sig]+=1
        target_object_count[t].add(key)
        object_target_counts[key][t]+=1
        if len(target_examples[t])<5:
            target_examples[t].append({
                "object":key[1],
                "source_offset":r["source"],
                "target_offset":t,
                "target_bytes":sig
            })
        src=r["source"]
        source_contexts[t][data[src:src+16].hex()]+=1

print("===== REPEATED TARGET OFFSETS =====")
for t in [24,34,44,54,64,76,14,54,0x2874,0x21e4,0xd24]:
    print("\nTARGET",t,hex(t))
    print("Objects:",len(target_object_count[t]))
    print("References:",sum(target_signatures[t].values()))
    print("Target byte patterns:")
    for sig,n in target_signatures[t].most_common(8):
        print(" ",n,sig)
    print("Examples:",target_examples[t][:3])

print("\n===== TARGET OFFSETS SHARED BY MOST OBJECTS =====")
ranked=sorted(
    target_object_count,
    key=lambda t:(len(target_object_count[t]),sum(target_signatures[t].values())),
    reverse=True
)
for t in ranked[:40]:
    print(
        t,hex(t),
        "objects",len(target_object_count[t]),
        "references",sum(target_signatures[t].values()),
        "patterns",len(target_signatures[t])
    )

print("\n===== TARGETS WITH MOST DIVERSE CONTENT =====")
for t in sorted(
    target_signatures,
    key=lambda x:len(target_signatures[x]),
    reverse=True
)[:25]:
    print(
        t,hex(t),
        "objects",len(target_object_count[t]),
        "patterns",len(target_signatures[t]),
        "top",target_signatures[t].most_common(3)
    )

print("\n===== OBJECTS WITH MOST UNIQUE TARGET OFFSETS =====")
for key,c in sorted(
    object_target_counts.items(),
    key=lambda x:len(x[1]),
    reverse=True
)[:20]:
    print(key,"unique targets",len(c),"references",sum(c.values()))

report={
    "objects_reconstructed":len(objects),
    "objects_with_relocations":len(relocs),
    "errors":errors,
    "target_offsets":{
        str(t):{
            "object_count":len(target_object_count[t]),
            "reference_count":sum(target_signatures[t].values()),
            "patterns":target_signatures[t].most_common(30),
            "examples":target_examples[t]
        }
        for t in ranked
    }
}

dest=EV/"POINTER_TARGET_STRUCTURE_ANALYSIS.json"
dest.write_text(json.dumps(report,indent=2))
print("\nErrors:",len(errors))
print("JSON:",dest)
