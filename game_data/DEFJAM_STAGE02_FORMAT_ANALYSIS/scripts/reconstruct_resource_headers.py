import json, struct, csv
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
EV = BASE / "evidence"

DATA = json.loads((EV/"DEEP_ORD_ORL_ANALYSIS.json").read_text())

def unpack(d):
    if not d.startswith(b"\x10\xfb"):
        return d
    expected=int.from_bytes(d[2:5],"big")
    src,out,ended=5,bytearray(),False

    def literal(n):
        nonlocal src
        if src+n>len(d): raise ValueError("Truncated literal")
        out.extend(d[src:src+n]); src+=n

    while src<len(d):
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
            literal(c&3); ended=True; break
        literal(nl)
        if dist>len(out) or len(out)+n>expected:
            raise ValueError("Invalid back-reference")
        for _ in range(n):
            out.append(out[-dist])
    if not ended or len(out)!=expected:
        raise ValueError("Invalid RefPack output")
    return bytes(out)

def cstr(b,o):
    if o>=len(b): return ""
    e=b.find(b"\0",o)
    if e<0: return ""
    return b[o:e].decode("utf-8","replace")

groups={}
for f in DATA["file_details"]:
    if f["ext"] in (".ord",".orl"):
        key=(str(Path(f["path"]).parent),f["stem"])
        groups.setdefault(key,{})[f["ext"]]=f["path"]

objects={}
errors=[]

for key,g in groups.items():
    if ".ord" not in g or ".orl" not in g:
        continue
    try:
        a=unpack((ROOT/g[".ord"]).read_bytes())
        b=unpack((ROOT/g[".orl"]).read_bytes())
        elf=a+b
        h=struct.unpack_from("<16sHHIIIIIHHHHHH",elf,0)
        shoff,shnum,shstrndx=h[6],h[12],h[13]
        secs=[struct.unpack_from("<IIIIIIIIII",elf,shoff+i*40)
              for i in range(shnum)]
        ss=secs[shstrndx]
        names=elf[ss[4]:ss[4]+ss[5]]
        byname={cstr(names,s[0]):s for s in secs}
        ds=byname[".data"]
        data=elf[ds[4]:ds[4]+ds[5]]
        rel=byname[".rel.data"]
        reloc=[]
        for off in range(rel[4],rel[4]+rel[5],8):
            roff,rinfo=struct.unpack_from("<II",elf,off)
            reloc.append((roff,rinfo>>8,rinfo&255))
        objects[key]={"data":data,"relocations":reloc}
    except Exception as e:
        errors.append({"object":key,"error":str(e)})

def dump(data,n=256):
    for off in range(0,min(n,len(data)),16):
        chunk=data[off:off+16]
        hx=" ".join(f"{x:02x}" for x in chunk)
        asc="".join(chr(x) if 32<=x<127 else "." for x in chunk)
        print(f"{off:04x}  {hx:<47}  {asc}")

def strings(data,limit=512):
    result=[]
    i=0
    while i<min(len(data),limit):
        if 32<=data[i]<127:
            j=i
            while j<min(len(data),limit) and 32<=data[j]<127:
                j+=1
            if j-i>=4:
                result.append((i,data[i:j].decode("ascii","replace")))
            i=j
        else:
            i+=1
    return result

def show(key):
    o=objects[key]
    data=o["data"]
    print("\n"+"="*75)
    print(key,".data size:",len(data))
    print("--- HEX DUMP ---")
    dump(data,256)
    print("--- STRINGS ---")
    for off,s in strings(data,512):
        print(hex(off),repr(s))
    print("--- RELOCATIONS IN FIRST 512 BYTES ---")
    for off,si,typ in o["relocations"]:
        if off<512:
            target=struct.unpack_from("<I",data,off)[0]
            print(f"source={off:#06x} target={target:#010x} symbol={si} type={typ}")

print("===== OBJECTS LOADED =====")
print("Objects:",len(objects),"Errors:",len(errors))

wanted=[
    ("MOTION/BLAZIN.VIV.contents","N0607_A"),
    ("MOTION/BLAZIN.VIV.contents","N0607_B"),
    ("MOTION/BLAZIN.VIV.contents","N0683_A"),
    ("MOTION/BLAZIN.VIV.contents","N06E4_A"),
    ("MOTION/WRES_ALL.VIV.contents","wres001"),
    ("MOTION/WRES_ALL.VIV.contents","wres005"),
    ("MOTION/WRES_ALL.VIV.contents","wres089"),
    ("MOTION/WRES_ALL.VIV.contents","wres112"),
    ("MOTION/BASE00.VIV.contents","base00"),
]

for key in wanted:
    if key in objects:
        show(key)
    else:
        print("\nMISSING:",key)

print("\n===== COMMON BYTE VALUES BY OFFSET =====")
for prefix in [
    "MOTION/BLAZIN.VIV.contents",
    "MOTION/WRES_ALL.VIV.contents"
]:
    selected=[(k,v["data"]) for k,v in objects.items()
              if k[0]==prefix and len(v["data"])>=256]
    if not selected: continue
    print("\nGROUP:",prefix,"objects:",len(selected))
    for off in range(0,128,4):
        vals=Counter(
            d[off:off+4].hex() for _,d in selected
        )
        value,count=vals.most_common(1)[0]
        if count>=max(3,int(len(selected)*0.25)):
            print(f"{off:04x}: {value}  {count}/{len(selected)}")

print("\n===== COMMON STRING PREFIXES =====")
for prefix in [
    "MOTION/BLAZIN.VIV.contents",
    "MOTION/WRES_ALL.VIV.contents"
]:
    freq=Counter()
    for k,v in objects.items():
        if k[0]==prefix:
            for off,s in strings(v["data"],512):
                if len(s)>=5:
                    freq[(off,s[:24])]+=1
    print("\n",prefix)
    for (off,s),n in freq.most_common(30):
        print(hex(off),n,repr(s))

report={
    "objects_loaded":len(objects),
    "errors":errors,
    "objects":{
        f"{k[0]}::{k[1]}":{
            "data_size":len(v["data"]),
            "first_512_hex":v["data"][:512].hex(),
            "strings":strings(v["data"],512),
            "relocations_first_512":[
                {"source":x[0],"symbol":x[1],"type":x[2],
                 "target":struct.unpack_from("<I",v["data"],x[0])[0]}
                for x in v["relocations"] if x[0]<512
            ]
        }
        for k,v in objects.items()
    }
}
dest=EV/"RESOURCE_HEADER_RECONSTRUCTION.json"
dest.write_text(json.dumps(report,indent=2))
print("\nJSON:",dest)
