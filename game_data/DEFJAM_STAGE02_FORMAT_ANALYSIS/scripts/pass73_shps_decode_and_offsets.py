from pathlib import Path
import json, hashlib

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
OUT = BASE / "reports/deep_pass_73"
OUT.mkdir(parents=True, exist_ok=True)

def decode_refpack(data):
    if len(data) < 6 or data[:2] != b"\x10\xfb":
        raise ValueError("Not a 10FB RefPack stream")
    expected = int.from_bytes(data[2:5], "big")
    if expected <= 0:
        raise ValueError("Invalid decompressed size")
    src, out, ended = 5, bytearray(), False

    def take_literals(n):
        nonlocal src
        if src+n > len(data):
            raise ValueError("Literal run exceeds input")
        if len(out)+n > expected:
            raise ValueError("Output exceeds declared size")
        out.extend(data[src:src+n])
        src += n

    while src < len(data):
        cmd=data[src]
        src+=1
        if cmd < 0x80:
            if src>=len(data):
                raise ValueError("Truncated short-copy command")
            b1=data[src]
            src+=1
            literals=cmd&3
            length=((cmd&0x1c)>>2)+3
            distance=(((cmd&0x60)<<3)|b1)+1
        elif cmd < 0xc0:
            if src+2>len(data):
                raise ValueError("Truncated medium-copy command")
            b1,b2=data[src],data[src+1]
            src+=2
            literals=(b1>>6)&3
            length=(cmd&0x3f)+4
            distance=(((b1&0x3f)<<8)|b2)+1
        elif cmd < 0xe0:
            if src+3>len(data):
                raise ValueError("Truncated long-copy command")
            b1,b2,b3=data[src],data[src+1],data[src+2]
            src+=3
            literals=cmd&3
            length=(((cmd&0x0c)<<6)|b3)+5
            distance=(((cmd&0x10)<<12)|(b1<<8)|b2)+1
        elif cmd < 0xfc:
            take_literals(((cmd&0x1f)*4)+4)
            continue
        else:
            take_literals(cmd&3)
            ended=True
            break

        take_literals(literals)
        if distance>len(out):
            raise ValueError("Back-reference before output start")
        if len(out)+length>expected:
            raise ValueError("Back-reference exceeds declared output size")
        for _ in range(length):
            out.append(out[-distance])

    if not ended:
        raise ValueError("End marker not found")
    if len(out)!=expected:
        raise ValueError(f"Size mismatch {len(out)} != {expected}")
    return bytes(out),src,len(data)-src

preferred = [
    "V2CP_210_0002_A01_01.ssh",
    "V2CP_210_0003_A01_01.ssh",
    "V2CP_210_0004_A01_01.ssh",
    "V2CP_210_0005_A01_01.ssh"
]
chosen=[]
for name in preferred:
    p=next(iter(ROOT.rglob(name)),None)
    if p:
        chosen.append(p)
if not chosen:
    raise SystemExit("Контрольные .ssh не найдены")

manifest_path=BASE/"reports/deep_pass_46/PASS46_MANIFEST.json"
manifest=json.loads(manifest_path.read_text())
records=manifest if isinstance(manifest,list) else manifest.get("blocks",manifest.get("manifest",[]))

report={"samples":[],"manifest_checks":[],"errors":[]}

for p in chosen:
    try:
        raw=p.read_bytes()
        dec,consumed,trailing=decode_refpack(raw)
        outp=OUT/(p.stem+".SHPS.decoded")
        outp.write_bytes(dec)

        hits={}
        for sig in [b"SHPS",b"EAGL",b"pl01",b"al01",b"TGA",b"VIF"]:
            positions=[]
            start=0
            while True:
                i=dec.find(sig,start)
                if i<0:
                    break
                positions.append(i)
                start=i+1
                if len(positions)>=20:
                    break
            hits[sig.decode()]=positions

        item={
            "source":str(p.relative_to(ROOT)),
            "compressed_size":len(raw),
            "declared_size":int.from_bytes(raw[2:5],"big"),
            "decoded_size":len(dec),
            "consumed":consumed,
            "trailing":trailing,
            "decoded_sha256":hashlib.sha256(dec).hexdigest(),
            "first128_hex":dec[:128].hex(" "),
            "first128_ascii":"".join(chr(x) if 32<=x<127 else "." for x in dec[:128]),
            "signature_offsets":hits,
            "saved_decoded":str(outp)
        }
        report["samples"].append(item)

        print("\nFILE:",item["source"])
        print("SIZE:",item["compressed_size"],"->",item["decoded_size"],
              "declared:",item["declared_size"],"trailing:",trailing)
        print("FIRST 128:",item["first128_hex"])
        print("ASCII:",item["first128_ascii"])
        print("SIGNATURES:",hits)

        rel=str(p.relative_to(ROOT)).replace("\\","/")
        related=[r for r in records if str(r.get("source","")).replace("\\","/").endswith(rel)]

        for r in related[:8]:
            off,end=int(r["offset"]),int(r["end"])
            block=dec[off:end] if 0<=off<=end<=len(dec) else b""
            block_path=Path(r.get("block_file",""))
            slice_hash=hashlib.sha256(block).hexdigest() if block else None
            disk_hash=hashlib.sha256(block_path.read_bytes()).hexdigest() if block_path.is_file() else None
            check={
                "source":rel,
                "name":r.get("name"),
                "offset":off,
                "end":end,
                "manifest_size":r.get("block_size"),
                "slice_size":len(block),
                "slice_sha256":slice_hash,
                "saved_block_sha256":disk_hash,
                "hash_match":bool(slice_hash and disk_hash and slice_hash==disk_hash),
                "slice_first32":block[:32].hex(" ")
            }
            report["manifest_checks"].append(check)
            print("BLOCK:",check)

    except Exception as e:
        report["errors"].append({"file":str(p),"error":str(e)})
        print("ERROR:",p,e)

dest=OUT/"PASS73_SHPS_DECODE_AND_OFFSETS.json"
dest.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
print("\nPASS73 JSON:",dest)
print("Decoded samples:",len(report["samples"]),
      "manifest checks:",len(report["manifest_checks"]),
      "errors:",len(report["errors"]))
