import os,re,json,csv,time,hashlib
import xml.etree.ElementTree as ET
from collections import Counter,defaultdict

BASE=os.path.expanduser(
    "~/storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
)
BIN=os.path.join(BASE,"extracted_big_containers")
DEC=os.path.join(BASE,"extracted_refpack_xml")
OUT=os.path.join(BASE,"reports/deep_pass_10")
os.makedirs(OUT,exist_ok=True)

start=time.time()
RX=re.compile(r"^trig\d{4}\.xml$",re.I)

def read_xml(path):
    if not os.path.isfile(path):
        return None
    try:
        return open(path,"rb").read()
    except:
        return None

def analyze(data):
    result={
        "valid":False,"root":None,"elements":0,
        "tags":Counter(),"attributes":Counter(),
        "values":[],"trigger_ids":[],"tendency_ids":[],
        "text_sample":""
    }
    if not data:
        return result
    text=data.decode("utf-8",errors="replace")
    result["text_sample"]=text[:5000]
    result["trigger_ids"]=sorted(set(
        re.findall(r"(?i)\btrig\d{4}\b",text)
    ))
    result["tendency_ids"]=sorted(set(
        re.findall(r"(?i)\btend\d{4}\b",text)
    ))
    try:
        root=ET.fromstring(text)
        result["valid"]=True
        result["root"]=root.tag
        for e in root.iter():
            result["elements"]+=1
            result["tags"][e.tag]+=1
            for k,v in e.attrib.items():
                result["attributes"][k]+=1
                if len(result["values"])<100:
                    result["values"].append({
                        "tag":e.tag,"attribute":k,"value":v
                    })
            val=(e.text or "").strip()
            if val and len(result["values"])<100:
                result["values"].append({
                    "tag":e.tag,"text":val[:300]
                })
    except Exception as e:
        result["error"]=str(e)[:300]
    return result

# Собираем все файлы trigXXXX.xml из извлечённых ресурсов.
files={}
for root,dirs,names in os.walk(BIN):
    for name in names:
        if RX.match(name):
            p=os.path.join(root,name)
            rel=os.path.relpath(p,BIN)
            files[rel]=p

print("Trigger XML files found:",len(files))

records=[]
roots=Counter()
all_tags=Counter()
all_attrs=Counter()
errors=[]
missing_decoded=[]
references=Counter()

matrix=os.path.join(
    BASE,"reports/deep_pass_08/TRIGGER_STAGE_MATRIX.csv"
)
if os.path.isfile(matrix):
    with open(matrix,encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            references[r["trigger_id"]]+=1

for i,(rel,path) in enumerate(sorted(files.items()),1):
    decoded=os.path.join(DEC,rel)
    raw=read_xml(decoded)
    source="decoded"
    if raw is None:
        raw=read_xml(path)
        source="original"
        missing_decoded.append(rel)

    info=analyze(raw)
    ident=os.path.basename(rel)[:-4].lower()
    roots[str(info["root"])]+=1
    all_tags.update(info["tags"])
    all_attrs.update(info["attributes"])

    rec={
        "file":rel,
        "id":ident,
        "source":source,
        "size":len(raw) if raw else 0,
        "sha256":hashlib.sha256(raw).hexdigest() if raw else None,
        "valid_xml":info["valid"],
        "root":info["root"],
        "elements":info["elements"],
        "tags":dict(info["tags"]),
        "attributes":dict(info["attributes"]),
        "trigger_ids":info["trigger_ids"],
        "tendency_ids":info["tendency_ids"],
        "values":info["values"],
        "text_sample":info["text_sample"],
        "error":info.get("error")
    }
    records.append(rec)
    if not info["valid"]:
        errors.append({"file":rel,"error":info.get("error")})

    if i%25==0:
        print("Analyzed:",i,"/",len(files))

# Проверяем, существуют ли файлы для всех ID из профилей.
defined={r["id"] for r in records}
referenced=set(references)
missing=sorted(referenced-defined)
unused=sorted(defined-referenced)

summary={
    "trigger_files_found":len(files),
    "valid_xml":sum(r["valid_xml"] for r in records),
    "invalid_xml":len(errors),
    "decoded_available":len(files)-len(missing_decoded),
    "unique_trigger_ids_in_profiles":len(referenced),
    "trigger_ids_with_files":len(referenced & defined),
    "profile_ids_without_files":len(missing),
    "trigger_files_not_referenced":len(unused),
    "total_elements":sum(r["elements"] for r in records),
    "root_tags":dict(roots),
    "top_tags":all_tags.most_common(60),
    "top_attributes":all_attrs.most_common(40),
    "elapsed_seconds":round(time.time()-start,2)
}

def dump(name,obj):
    with open(os.path.join(OUT,name),"w",encoding="utf-8") as f:
        json.dump(obj,f,ensure_ascii=False,indent=2)

dump("TRIGGER_FILE_ANALYSIS.json",records)
dump("DEEP_PASS_10_SUMMARY.json",summary)
dump("TRIGGER_IDS_WITHOUT_FILES.json",missing)
dump("UNREFERENCED_TRIGGER_FILES.json",unused)
dump("TRIGGER_XML_ERRORS.json",errors)
dump("TRIGGER_XML_WITHOUT_DECODED.json",missing_decoded)

print("\n===== DEEP PASS 10 SUMMARY =====")
print(json.dumps(summary,ensure_ascii=False,indent=2))

print("\n===== TRIGGER FILES: FIRST 20 =====")
for r in records[:20]:
    print(
        r["id"],"root=",r["root"],
        "elements=",r["elements"],
        "tags=",list(r["tags"].items())[:12],
        "refs=",r["trigger_ids"]
    )

print("\n===== UNIQUE ROOT TAGS =====")
for k,v in roots.most_common():
    print(k,v)

print("\n===== TOP ELEMENT TAGS =====")
for k,v in all_tags.most_common(60):
    print(k,v)

print("\n===== SAMPLE TRIGGER CONTENTS =====")
for r in records[:8]:
    print("\n---",r["id"],"---")
    print(r["text_sample"][:2500])

print("\n===== MISSING PROFILE IDS =====")
print(missing[:100])

print("\n===== UNREFERENCED FILES =====")
print(unused[:100])

print("\nReports:",OUT)
