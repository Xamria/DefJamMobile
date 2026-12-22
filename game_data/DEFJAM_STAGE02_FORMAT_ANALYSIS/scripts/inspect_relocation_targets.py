import json, struct, csv
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
DATA = json.loads((BASE/"evidence/DEEP_ORD_ORL_ANALYSIS.json").read_text())

def unpack(d):
    if d[:2] != b"\x10\xfb":
        return d
    expected = int.from_bytes(d[2:5], "big")
    src, out, ended = 5, bytearray(), False

    def literal(n):
        nonlocal src
        if src+n > len(d): raise ValueError("Truncated literal")
        out.extend(d[src:src+n])
        src += n

    while src < len(d):
        c=d[src]; src+=1
        if c<0x80:
            b=d[src]; src+=1
            nl,n=c&3,((c&0x1c)>>2)+3
            dist=(((c&0x60)<<3)|b)+1
        elif c<0xc0:
            b1,b2=d[src:src+2]; src+=2
            nl,n=(b1>>6)&3,(c&0x3f)+4
            dist=(((b1&0x3f)<<8)|b2)+1
        elif c<0xe0:
            b1,b2,b3=d[src:src+3]; src+=3
            nl,n=c&3,(((c&0x0c)<<6)|b3)+5
            dist=(((c&0x10)<<12)|(b1<<8)|b2)+1
        elif c<0xfc:
            literal((c&0x1f)*4+4)
            continue
        else:
            literal(c&3)
            ended=True
            break
        literal(nl)
        if dist>len(out): raise ValueError("Bad back-reference")
        for _ in range(n):
            out.append(out[-dist])
    if not ended or len(out)!=expected:
        raise ValueError("Bad RefPack output")
    return bytes(out)

def cstr(b,o):
    if o>=len(b): return ""
    e=b.find(b"\0",o)
    return b[o:e if e>=0 else len(b)].decode("utf-8","replace")

groups={}
for f in DATA["file_details"]:
    if f["ext"] in (".ord",".orl"):
        key=(str(Path(f["path"]).parent),f["stem"])
        groups.setdefault(key,{})[f["ext"]]=f["path"]

idx_counts=Counter()
idx_objects=defaultdict(Counter)
addends=defaultdict(Counter)
target_offsets=defaultdict(list)
errors=[]
rows=[]

for key,g in sorted(groups.items()):
    if ".ord" not in g or ".orl" not in g: continue
    try:
        a=unpack((ROOT/g[".ord"]).read_bytes())
        b=unpack((ROOT/g[".orl"]).read_bytes())
        elf=a+b
        h=struct.unpack_from("<16sHHIIIIIHHHHHH",elf,0)
        shoff,shentsize,shnum,shstrndx=h[6],h[11],h[12],h[13]
        secs=[]
        for i in range(shnum):
            secs.append(struct.unpack_from("<IIIIIIIIII",elf,shoff+i*shentsize))
        shstr=secs[shstrndx]
        names=elf[shstr[4]:shstr[4]+shstr[5]]
        byname={cstr(names,s[0]):s for s in secs}
        sym=byname[".symtab"]
        rel=byname[".rel.data"]
        dat=byname[".data"]
        strsec=secs[sym[6]]
        strings=elf[strsec[4]:strsec[4]+strsec[5]]

        symbols=[]
        for off in range(sym[4],sym[4]+sym[5],16):
            no,val,size,info,other,shndx=struct.unpack_from("<IIIBBH",elf,off)
            symbols.append({
                "name":cstr(strings,no),"value":val,"size":size,
                "info":info,"other":other,"shndx":shndx
            })

        for off in range(rel[4],rel[4]+rel[5],8):
            roff,rinfo=struct.unpack_from("<II",elf,off)
            si,typ=rinfo>>8,rinfo&255
            if si>=len(symbols):
                errors.append([key,si,"bad symbol index"])
                continue
            symb=symbols[si]
            addend=struct.unpack_from("<I",elf,dat[4]+roff)[0] if roff+4<=dat[5] else None
            idx_counts[si]+=1
            idx_objects[si][key[1]]+=1
            if addend is not None: addends[si][addend]+=1
            target_offsets[si].append(roff)
            rows.append([
                key[0],key[1],roff,si,typ,symb["name"],
                symb["value"],symb["shndx"],addend
            ])
    except Exception as e:
        errors.append([key,str(e)])

print("===== SYMBOL TABLE INDEXES USED BY RELOCATIONS =====")
for si,count in sorted(idx_counts.items()):
    print("\nSYMBOL INDEX:",si,"RELOCATIONS:",count)
    print("OBJECTS:",len(idx_objects[si]))
    print("MOST COMMON OBJECTS:",idx_objects[si].most_common(8))
    print("MOST COMMON DATA WORDS:",addends[si].most_common(15))

print("\n===== RELOCATION TARGET ALIGNMENT =====")
for si,offs in sorted(target_offsets.items()):
    print("symbol",si,
          "aligned4",sum(x%4==0 for x in offs),
          "unaligned",sum(x%4!=0 for x in offs),
          "min",min(offs),"max",max(offs))

print("\n===== SAMPLE SYMBOL TABLES =====")
shown=0
for key,g in sorted(groups.items()):
    if ".ord" not in g or ".orl" not in g: continue
    try:
        a=unpack((ROOT/g[".ord"]).read_bytes())
        b=unpack((ROOT/g[".orl"]).read_bytes())
        elf=a+b
        h=struct.unpack_from("<16sHHIIIIIHHHHHH",elf,0)
        shoff,shnum,shstrndx=h[6],h[12],h[13]
        secs=[struct.unpack_from("<IIIIIIIIII",elf,shoff+i*40) for i in range(shnum)]
        ss=secs[shstrndx]
        names=elf[ss[4]:ss[4]+ss[5]]
        byname={cstr(names,s[0]):s for s in secs}
        sym=byname[".symtab"]
        st=secs[sym[6]]
        strings=elf[st[4]:st[4]+st[5]]
        print("\n",key)
        for i,off in enumerate(range(sym[4],sym[4]+sym[5],16)):
            no,val,size,info,other,shndx=struct.unpack_from("<IIIBBH",elf,off)
            print(i,repr(cstr(strings,no)),"value",hex(val),
                  "size",size,"info",hex(info),"shndx",shndx)
        shown+=1
        if shown==3: break
    except Exception as e:
        print("sample error",e)

out=BASE/"evidence/RELOCATION_TARGETS_ANALYSIS.json"
out.write_text(json.dumps({
    "symbol_index_counts":dict(idx_counts),
    "object_counts":{str(k):dict(v) for k,v in idx_objects.items()},
    "common_addends":{str(k):v.most_common(100) for k,v in addends.items()},
    "errors":errors
},indent=2))

with (BASE/"evidence/ALL_RELOCATION_TARGETS.csv").open("w",newline="") as f:
    w=csv.writer(f)
    w.writerow(["path","object","offset","symbol_index","type",
                "symbol_name","symbol_value","symbol_section","data_word"])
    w.writerows(rows)

print("\nErrors:",len(errors))
print("JSON:",out)
print("CSV:",BASE/"evidence/ALL_RELOCATION_TARGETS.csv")
