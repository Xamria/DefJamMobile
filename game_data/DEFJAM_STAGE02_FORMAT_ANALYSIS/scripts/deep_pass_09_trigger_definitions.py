import os, re, json, csv, hashlib, time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

BASE=os.path.expanduser(
    "~/storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
)
XMLROOT=os.path.join(BASE,"extracted_refpack_xml")
BINROOT=os.path.join(BASE,"extracted_big_containers")
OUT=os.path.join(BASE,"reports/deep_pass_09")
os.makedirs(OUT,exist_ok=True)

start=time.time()

ID_RE=re.compile(r'\btrig\d{4}\b',re.I)
TEND_RE=re.compile(r'\btend\d{4}\b',re.I)
WORD_RE=re.compile(r'\btrigger\b',re.I)

xml_summary=Counter()
tag_ids=defaultdict(Counter)
root_ids=defaultdict(Counter)
behavior_samples=[]
xml_files=[]
id_contexts=defaultdict(list)
tend_contexts=defaultdict(list)
parse_errors=[]

print("===== PASS 09A: XML STRUCTURE =====")

for root,dirs,files in os.walk(XMLROOT):
    for fn in files:
        path=os.path.join(root,fn)
        rel=os.path.relpath(path,XMLROOT)
        try:
            raw=open(path,"rb").read()
            text=raw.decode("utf-8",errors="replace")
            ids=ID_RE.findall(text)
            tends=TEND_RE.findall(text)
            words=WORD_RE.findall(text)

            xml_summary["files"]+=1
            xml_summary["trigger_occurrences"]+=len(ids)
            xml_summary["tendency_occurrences"]+=len(tends)
            xml_summary["trigger_word_occurrences"]+=len(words)

            try:
                tree=ET.fromstring(text)
                root_tag=tree.tag
                xml_summary["valid_xml"]+=1
                root_ids[root_tag].update(ids)

                if root_tag.lower()=="behavior":
                    rec={
                        "file":rel,
                        "root":root_tag,
                        "elements":len(list(tree.iter())),
                        "trigger_ids":sorted(set(ids)),
                        "tendency_ids":sorted(set(tends)),
                        "sample":text[:3000]
                    }
                    behavior_samples.append(rec)

                for elem in tree.iter():
                    tag=elem.tag
                    value=elem.text or ""
                    found=ID_RE.findall(value)
                    found_t=TEND_RE.findall(value)
                    tag_ids[tag].update(found)

                    for ident in found:
                        if len(id_contexts[ident])<12:
                            id_contexts[ident].append({
                                "file":rel,
                                "tag":tag,
                                "value":value.strip()[:300]
                            })
                    for ident in found_t:
                        if len(tend_contexts[ident])<8:
                            tend_contexts[ident].append({
                                "file":rel,
                                "tag":tag,
                                "value":value.strip()[:300]
                            })

            except Exception as e:
                xml_summary["parse_errors"]+=1
                if len(parse_errors)<100:
                    parse_errors.append({"file":rel,"error":str(e)[:300]})

            if ids or tends or words:
                xml_files.append({
                    "file":rel,
                    "root":(
                        tree.tag if 'tree' in locals()
                        and 'root_tag' in locals() else None
                    ),
                    "trigger_ids":sorted(set(ids)),
                    "tendency_ids":sorted(set(tends)),
                    "trigger_words":len(words)
                })

        except Exception as e:
            xml_summary["read_errors"]+=1
            parse_errors.append({"file":rel,"error":str(e)[:300]})

    if xml_summary["files"] and xml_summary["files"]%200==0:
        print("XML files:",xml_summary["files"])

# Бинарный поиск по извлечённым ресурсам.
print("\n===== PASS 09B: BINARY TOKEN SCAN =====")

PAT=re.compile(
    rb'(?i)trig[0-9]{4}|tend[0-9]{4}|trigger'
)
binary_summary=Counter()
binary_hits=[]
MAX_HITS=10000
CHUNK=1024*1024
OVERLAP=128

for root,dirs,files in os.walk(BINROOT):
    for fn in files:
        path=os.path.join(root,fn)
        rel=os.path.relpath(path,BINROOT)
        binary_summary["files"]+=1
        try:
            size=os.path.getsize(path)
            binary_summary["bytes"]+=size
            with open(path,"rb") as f:
                offset=0
                tail=b""
                while True:
                    chunk=f.read(CHUNK)
                    if not chunk:
                        break
                    data=tail+chunk
                    base=offset-len(tail)

                    for m in PAT.finditer(data):
                        absolute=base+m.start()
                        token=m.group().decode("ascii","replace").lower()
                        binary_summary["token_"+token]+=1
                        binary_summary["files_with_tokens"]+=(
                            1 if len(binary_hits)<MAX_HITS else 0
                        )
                        if len(binary_hits)<MAX_HITS:
                            binary_hits.append({
                                "file":rel,
                                "offset":absolute,
                                "token":token,
                                "context":data[
                                    max(0,m.start()-24):
                                    min(len(data),m.end()+40)
                                ].hex()
                            })

                    offset+=len(chunk)
                    tail=data[-OVERLAP:]

        except Exception as e:
            binary_summary["errors"]+=1

        if binary_summary["files"]%5000==0:
            print("Binary files:",binary_summary["files"])

# Статистика по стадиям
matrix_path=os.path.join(
    BASE,"reports/deep_pass_08/TRIGGER_STAGE_MATRIX.csv"
)
stage_counts=Counter()
profile_counts=Counter()
if os.path.exists(matrix_path):
    with open(matrix_path,encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            stage_counts[(r["stage"],r["trigger_id"])]+=1
            profile_counts[r["profile"]]+=1

summary={
    "xml":dict(xml_summary),
    "binary":dict(binary_summary),
    "unique_trigger_ids":len(id_contexts),
    "unique_tendency_ids":len(tend_contexts),
    "behavior_xml_files":len(behavior_samples),
    "xml_files_with_identifiers":len(xml_files),
    "binary_hits_saved":len(binary_hits),
    "elapsed_seconds":round(time.time()-start,2)
}

def dump(name,obj):
    with open(os.path.join(OUT,name),"w",encoding="utf-8") as f:
        json.dump(obj,f,ensure_ascii=False,indent=2)

dump("DEEP_PASS_09_SUMMARY.json",summary)
dump("XML_TRIGGER_TAG_CONTEXTS.json",dict(id_contexts))
dump("XML_TENDENCY_TAG_CONTEXTS.json",dict(tend_contexts))
dump("XML_TRIGGER_FILE_INDEX.json",xml_files)
dump("BEHAVIOR_XML_SAMPLES.json",behavior_samples)
dump("BINARY_TRIGGER_TOKEN_HITS.json",binary_hits)
dump("XML_PARSE_ERRORS.json",parse_errors)
dump("TRIGGER_TAG_DISTRIBUTION.json",{
    k:dict(v) for k,v in tag_ids.items()
})
dump("TRIGGER_ROOT_DISTRIBUTION.json",{
    k:dict(v) for k,v in root_ids.items()
})
dump("TRIGGER_STAGE_COUNTS.json",{
    stage:{ident:n for (s,ident),n in stage_counts.items() if s==stage}
    for stage in sorted({s for s,i in stage_counts})
})

print("\n===== DEEP PASS 09 SUMMARY =====")
print(json.dumps(summary,ensure_ascii=False,indent=2))

print("\n===== TRIGGER TAG DISTRIBUTION =====")
for tag,count in sorted(
    ((k,sum(v.values())) for k,v in tag_ids.items()),
    key=lambda x:-x[1]
)[:40]:
    print(tag,count)

print("\n===== XML ROOT DISTRIBUTION =====")
for tag,count in sorted(
    ((k,sum(v.values())) for k,v in root_ids.items()),
    key=lambda x:-x[1]
)[:30]:
    print(tag,count)

print("\n===== BEHAVIOR XML SAMPLES =====")
for item in behavior_samples[:8]:
    print(item["file"],"elements=",item["elements"],
          "triggers=",item["trigger_ids"],
          "tendencies=",item["tendency_ids"])

print("\n===== BINARY TOKEN HITS =====")
for item in binary_hits[:30]:
    print(item["file"],hex(item["offset"]),item["token"])

print("\nReports:",OUT)
