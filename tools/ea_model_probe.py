#!/usr/bin/env python3
"""Produce evidence-backed EAGL model/relocation maps; does not decode meshes."""
from __future__ import annotations
import argparse, json, math, struct, sys
from pathlib import Path
from typing import Any
try:
    from .ea_model_inspect import ModelFormatError, parse_elf_object
except ImportError:
    from ea_model_inspect import ModelFormatError, parse_elf_object

try:
    from .ea_skeleton_hierarchy import infer_hierarchy, candidate_rest_pose
except ImportError:
    from ea_skeleton_hierarchy import infer_hierarchy, candidate_rest_pose

def probe_elf_object(data: bytes, window_size: int = 64) -> dict[str, Any]:
    parsed = parse_elf_object(data)
    shoff = struct.unpack_from("<I", data, 32)[0]
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 46)
    headers = []
    for index in range(shnum):
        pos = shoff + index * shentsize
        name, kind, flags, address, offset, size, link, info, align, entsize = struct.unpack_from("<IIIIIIIIII", data, pos)
        headers.append({"index":index,"name_offset":name,"type":kind,"flags":flags,"address":address,"offset":offset,"size":size,"link":link,"info":info,"alignment":align,"entry_size":entsize})
    names_header = headers[shstrndx]
    names_data = data[names_header["offset"]:names_header["offset"] + names_header["size"]]
    for section in headers:
        no = section["name_offset"]
        end = names_data.find(b"\0", no) if no < len(names_data) else -1
        if end < 0:
            raise ModelFormatError("Invalid ELF section name while probing")
        section["name"] = names_data[no:end].decode("utf-8", errors="replace")
    by_index = {s["index"]:s for s in headers}
    def section_bytes(index: int) -> bytes:
        section = by_index.get(index)
        if not section or index == 0: return b""
        if section["type"] == 8: return bytes(section["size"])
        return data[section["offset"]:section["offset"] + section["size"]]
    sections = [{k:s[k] for k in ("index","name","type","flags","size","alignment","entry_size")} for s in headers if s["index"]]
    anchors = []
    for symbol in parsed["symbols"]:
        name = symbol["name"]
        if not name.startswith(("__Model:::","__BBOX:::","__EAGL::GeoPrimState:::","__Skeleton:::","__Bone:::","__EAGL::TAR:::","__Morph:::")): continue
        section = by_index.get(symbol["section_index"])
        item = {"name":name,"value":symbol["value"],"size":symbol["size"],"section_index":symbol["section_index"],"section":section["name"] if section else None}
        if section and symbol["value"] <= section["size"]:
            payload = section_bytes(symbol["section_index"])
            start = symbol["value"]
            end = min(len(payload), start + max(symbol["size"], window_size))
            item.update({"window_offset":start,"window_hex":payload[start:end].hex(),"window_length":end-start})
        else:
            item.update({"window_hex":None,"window_length":0})
        anchors.append(item)
    data_section_index = next((s["index"] for s in headers if s["name"] == ".data"), None)
    data_payload = parsed["data_section"]
    bone_symbols = sorted(
        (a for a in anchors if a["name"].startswith("__Bone:::") and a["section_index"] == data_section_index),
        key=lambda a: a["value"],
    )
    bbox_symbols = [a for a in anchors if a["name"].startswith("__BBOX:::") and a["section_index"] == data_section_index]
    skeleton_symbols = [a for a in anchors if a["name"].startswith("__Skeleton:::") and a["section_index"] == data_section_index]
    bone_table = {"status": "not_present" if not bone_symbols else "partial", "record_size_bytes": 16, "record_count": len(bone_symbols)}
    if bone_symbols:
        values = [a["value"] for a in bone_symbols]
        in_bounds = all(value + 16 <= len(data_payload) for value in values)
        records = [struct.unpack_from("<4I", data_payload, value) for value in values] if in_bounds else []
        stride_verified = len(values) > 0 and all(values[i] == values[0] + i * 16 for i in range(len(values)))
        ordinal_verified = bool(records) and [record[0] for record in records] == list(range(len(records)))
        reserved_zero = bool(records) and all(record[1:] == (0, 0, 0) for record in records)
        bbox_offset = bbox_symbols[0]["value"] if len(bbox_symbols) == 1 else None
        skeleton_offset = skeleton_symbols[0]["value"] if len(skeleton_symbols) == 1 else None
        bbox_prefix = values[0] - bbox_offset if bbox_offset is not None else None
        table_end = values[0] + 16 * len(values)
        skeleton_follows = skeleton_offset == table_end if skeleton_offset is not None else False
        skeleton_count_value = (
            struct.unpack_from("<I", data_payload, skeleton_offset + 8)[0]
            if skeleton_offset is not None and skeleton_offset + 12 <= len(data_payload)
            else None
        )
        skeleton_count_matches = skeleton_count_value == len(values)
        verified = bool(
            in_bounds and stride_verified and ordinal_verified and reserved_zero
            and bbox_prefix == 32 and skeleton_follows and skeleton_count_matches
        )
        bone_table.update({
            "status": "verified" if verified else "partial",
            "record_size_bytes": 16,
            "record_count": len(values),
            "first_record_offset": values[0],
            "last_record_offset": values[-1],
            "all_records_in_data_bounds": in_bounds,
            "records_contiguous_at_16_byte_stride": stride_verified,
            "ordinal_index_sequence_verified": ordinal_verified,
            "reserved_words_zero": reserved_zero,
            "bbox_to_bone_table_offset": bbox_prefix,
            "bone_table_end_offset": table_end,
            "skeleton_anchor_offset": skeleton_offset,
            "skeleton_follows_immediately": skeleton_follows,
            "skeleton_count_field_offset": 8,
            "skeleton_count_field_value": skeleton_count_value,
            "skeleton_count_matches_bone_records": skeleton_count_matches,
            "first_index": records[0][0] if records else None,
            "last_index": records[-1][0] if records else None,
            "interpretation": "Symbol-labelled 16-byte bone records with a sequential ordinal at byte 0; parent hierarchy, transforms and skin weights are not decoded.",
        })
    bone_entries = []
    for anchor in bone_symbols:
        offset = anchor["value"]
        if offset + 16 <= len(data_payload):
            words = struct.unpack_from("<4I", data_payload, offset)
            bone_entries.append({
                "index": words[0],
                "symbol": anchor["name"],
                "data_offset": offset,
                "record_words_u32": list(words),
            })
    skeleton_header = None
    if len(skeleton_symbols) == 1:
        offset = skeleton_symbols[0]["value"]
        if offset + 64 <= len(data_payload):
            words = struct.unpack_from("<16I", data_payload, offset)
            skeleton_header = {
                "symbol": skeleton_symbols[0]["name"],
                "data_offset": offset,
                "raw_words_u32": list(words),
                "raw_hex": data_payload[offset:offset + 64].hex(),
                "interpretation": "Raw 16-word header snapshot; fields other than the independently checked bone-count word at +8 are not interpreted.",
            }
    candidate_transform_table = {"status": "not_present"}
    if bone_table.get("status") == "verified" and skeleton_header is not None:
        matrix_start = bone_table["skeleton_anchor_offset"] + 64
        matrix_stride = 112
        matrix_size = 64
        matrix_count = bone_table["record_count"]
        matrix_end = matrix_start + (matrix_count - 1) * matrix_stride + matrix_size
        matrices_in_bounds = matrix_end <= len(data_payload)
        finite_matrices = True
        homogeneous_w_values = []
        interstitial_last_words = []
        interstitial_word_3_values = []
        interstitial_records = []
        if matrices_in_bounds:
            for matrix_index in range(matrix_count):
                matrix_offset = matrix_start + matrix_index * matrix_stride
                values = struct.unpack_from("<16f", data_payload, matrix_offset)
                finite_matrices = finite_matrices and all(
                    math.isfinite(value) for value in values
                )
                homogeneous_w_values.append(values[15])
                if matrix_index < matrix_count - 1:
                    metadata_offset = matrix_offset + matrix_size
                    metadata_words = struct.unpack_from("<12I", data_payload, metadata_offset)
                    interstitial_word_3_values.append(metadata_words[3])
                    interstitial_last_words.append(metadata_words[-1])
                    interstitial_records.append({
                        "bone_index": matrix_index,
                        "words_u32": list(metadata_words),
                    })
        w_values_are_one = bool(homogeneous_w_values) and all(
            abs(value - 1.0) <= 1e-5 for value in homogeneous_w_values
        )
        interstitial_word_permutation = (
            len(interstitial_last_words) == matrix_count - 1
            and sorted(interstitial_last_words) == list(range(1, matrix_count))
        )
        word_3_indices_in_range = (
            len(interstitial_word_3_values) == matrix_count - 1
            and all(0 <= value < matrix_count for value in interstitial_word_3_values)
        )
        bone_reference_entries = []
        if word_3_indices_in_range:
            for bone_index, reference_index in enumerate(interstitial_word_3_values):
                bone_reference_entries.append({
                    "bone_index": bone_index,
                    "bone_symbol": bone_entries[bone_index]["symbol"],
                    "word_3_candidate_index": reference_index,
                    "word_3_candidate_symbol": bone_entries[reference_index]["symbol"],
                    "is_self_reference": reference_index == bone_index,
                })
        word_3_self_reference_count = sum(
            value == index for index, value in enumerate(interstitial_word_3_values)
        )
        word_3_non_self_reference_count = (
            len(interstitial_word_3_values) - word_3_self_reference_count
        )
        candidate_verified = (
            matrices_in_bounds and finite_matrices and w_values_are_one
            and interstitial_word_permutation and word_3_indices_in_range
        )
        candidate_transform_table = {
            "status": "repeatable_candidate_pattern" if candidate_verified else "partial",
            "matrix_count": matrix_count,
            "matrix_start_offset": matrix_start,
            "matrix_stride_bytes": matrix_stride,
            "matrix_size_bytes": matrix_size,
            "matrix_span_end_offset": matrix_end,
            "interstitial_gap_bytes": matrix_stride - matrix_size,
            "matrices_in_data_bounds": matrices_in_bounds,
            "all_matrix_words_finite_f32": finite_matrices,
            "all_matrix_word_15_values_equal_one": w_values_are_one,
            "interstitial_record_count": len(interstitial_last_words),
            "interstitial_word_11_values": interstitial_last_words,
            "interstitial_word_11_is_permutation_1_to_n_minus_1": interstitial_word_permutation,
            "interstitial_word_3_candidate_values": interstitial_word_3_values,
            "interstitial_word_3_values_in_range": word_3_indices_in_range,
            "interstitial_word_3_self_reference_count": word_3_self_reference_count,
            "interstitial_word_3_non_self_reference_count": word_3_non_self_reference_count,
            "interstitial_word_3_candidate_entries": bone_reference_entries,
            "interstitial_records": interstitial_records,
            "interpretation": (
                "Candidate matrix/metadata layout only: 64-byte blocks of 16 finite "
                "little-endian float32 values repeat at 112-byte stride after the "
                "skeleton header; each matrix block has word 15 equal to 1.0, and "
                "the last word in each 48-byte interstitial block forms a permutation "
                "of 1..N-1 in these samples. Matrix coordinate convention, matrix "
                "meaning, interstitial field semantics and parent-child hierarchy "
                "are not established."
            ),
        }
    # The 48-byte gaps resemble scale, quaternion, translation and an
    # integer index. Keep these as candidates, not a verified hierarchy.
    candidate_trs = {"status": "not_verified"}
    if candidate_transform_table.get("status") == "repeatable_candidate_pattern":
        records = candidate_transform_table["interstitial_records"]
        entries = []
        for record in records:
            words = record["words_u32"]
            floats = struct.unpack("<12f", struct.pack("<12I", *words))
            entries.append({
                "gap_after_matrix": record["bone_index"],
                "candidate_index": words[11],
                "candidate_scale": list(floats[:3]),
                "candidate_quaternion_xyzw": list(floats[4:8]),
                "candidate_translation": list(floats[8:11]),
                "raw_words_u32": words,
            })
        finite = all(math.isfinite(v) for e in entries
                     for key in ("candidate_scale", "candidate_quaternion_xyzw", "candidate_translation")
                     for v in e[key])
        unit_quaternions = finite and all(
            abs(sum(v*v for v in e["candidate_quaternion_xyzw"]) - 1.0) < 1e-4
            for e in entries)
        indices = sorted(e["candidate_index"] for e in entries)
        permutation = indices == list(range(1, candidate_transform_table["matrix_count"]))
        candidate_trs = {
            "status": "candidate_only",
            "finite": finite,
            "unit_quaternions": unit_quaternions,
            "indices_permute_nonroot_bones": permutation,
            "entries": sorted(entries, key=lambda e: e["candidate_index"]),
            "interpretation": "Possible TRS records indexed by final word; coordinate space, quaternion convention, root transform and parent hierarchy remain unverified.",
        }
    hierarchy = {"status": "not_available"}
    if candidate_transform_table.get("status") == "repeatable_candidate_pattern":
        hierarchy = infer_hierarchy(data_payload, candidate_transform_table["matrix_start_offset"], candidate_transform_table["matrix_count"])
    rest_pose = {"status": "hierarchy_unavailable"}
    if candidate_transform_table.get("status") == "repeatable_candidate_pattern":
        rest_pose = candidate_rest_pose(data_payload, candidate_transform_table["matrix_start_offset"],
                                        candidate_transform_table["matrix_count"], hierarchy)
    relocations = []
    for relsec in headers:
        if relsec["type"] not in (4,9): continue
        target = by_index.get(relsec["info"])
        symtab = by_index.get(relsec["link"])
        symbols = []
        if symtab and symtab["type"] == 2:
            strings_sec = by_index.get(symtab["link"])
            strings = section_bytes(strings_sec["index"]) if strings_sec else b""
            ent = symtab["entry_size"] or 16
            for pos in range(symtab["offset"], symtab["offset"]+symtab["size"], ent):
                no,value,size = struct.unpack_from("<III",data,pos)
                info,other,shndx = struct.unpack_from("<BBH",data,pos+12)
                stop = strings.find(b"\0",no) if no < len(strings) else -1
                nm = strings[no:stop].decode("utf-8",errors="replace") if stop >= 0 and no else ""
                symbols.append({"name":nm,"value":value,"size":size,"section_index":shndx,"info":info})
        ent = relsec["entry_size"] or (12 if relsec["type"] == 4 else 8)
        expected = 12 if relsec["type"] == 4 else 8
        if ent < expected or relsec["size"] % ent: raise ModelFormatError("Invalid relocation table: "+relsec["name"])
        target_data = section_bytes(relsec["info"])
        for pos in range(relsec["offset"],relsec["offset"]+relsec["size"],ent):
            target_offset,info_word = struct.unpack_from("<II",data,pos)
            sym_index,rel_type = info_word >> 8, info_word & 255
            sym = symbols[sym_index] if sym_index < len(symbols) else None
            item = {"relocation_section":relsec["name"],"target_section":target["name"] if target else None,"target_section_index":relsec["info"],"target_offset":target_offset,"type":rel_type,"symbol_index":sym_index,"symbol":sym["name"] if sym else None,"symbol_section_index":sym["section_index"] if sym else None,"symbol_value":sym["value"] if sym else None}
            if relsec["type"] == 9 and target_offset+4 <= len(target_data):
                item["implicit_addend_u32"] = struct.unpack_from("<I",target_data,target_offset)[0]
            if relsec["type"] == 4:
                item["explicit_addend"] = struct.unpack_from("<i",data,pos+8)[0]
            relocations.append(item)
    if bone_table.get("status") == "verified":
        bone_start = bone_table["first_record_offset"]
        bone_end = bone_table["bone_table_end_offset"]
        skeleton_start = bone_table["skeleton_anchor_offset"]
        bone_table["relocations_inside_bone_records"] = sum(
            1 for item in relocations
            if item["target_section_index"] == data_section_index
            and bone_start <= item["target_offset"] < bone_end
        )
        bone_table["relocations_inside_skeleton_header_64_bytes"] = sum(
            1 for item in relocations
            if item["target_section_index"] == data_section_index
            and skeleton_start <= item["target_offset"] < skeleton_start + 64
        )
    symbols_by_location = {}
    for symbol in parsed["symbols"]:
        if symbol["name"] and symbol["section_index"] != 0:
            key = (symbol["section_index"], symbol["value"])
            symbols_by_location.setdefault(key, []).append(symbol["name"])
    resolved_count = 0
    for item in relocations:
        addend = item.get("implicit_addend_u32")
        if addend is None or item["symbol_section_index"] != item["target_section_index"]:
            continue
        matches = sorted(set(symbols_by_location.get((item["target_section_index"], addend), [])))
        if matches:
            item["resolved_target_symbols_exact"] = matches
            resolved_count += 1
    grouped = {}
    for item in relocations:
        key = item["target_section"] or "<unknown>"
        grouped[key] = grouped.get(key,0)+1
    data_symbols = []
    for symbol in parsed["symbols"]:
        if symbol["section_index"] != data_section_index or not symbol["name"]:
            continue
        info = symbol["info"]
        data_symbols.append({
            "name": symbol["name"],
            "value": symbol["value"],
            "size": symbol["size"],
            "binding": info >> 4,
            "type": info & 15,
            "info": info,
        })
    data_symbols.sort(key=lambda item: (item["value"], item["name"]))
    for index, symbol in enumerate(data_symbols):
        next_value = next(
            (item["value"] for item in data_symbols[index + 1:]
             if item["value"] > symbol["value"]),
            None,
        )
        symbol["next_named_symbol_delta"] = (
            next_value - symbol["value"] if next_value is not None else None
        )
    return {"schema":1,"format":"ELF32 little-endian MIPS ET_REL","summary":{"section_count":len(sections),"data_symbol_count":len(data_symbols),"model_anchor_count":sum(a["name"].startswith("__Model:::") for a in anchors),"bbox_anchor_count":sum(a["name"].startswith("__BBOX:::") for a in anchors),"bone_anchor_count":sum(a["name"].startswith("__Bone:::") for a in anchors),"skeleton_anchor_count":sum(a["name"].startswith("__Skeleton:::") for a in anchors),"shape_anchor_count":sum(a["name"].startswith("__EAGL::TAR:::") for a in anchors),"primitive_state_anchor_count":sum(a["name"].startswith("__EAGL::GeoPrimState:::") for a in anchors),"morph_anchor_count":sum(a["name"].startswith("__Morph:::") for a in anchors),"relocation_count":len(relocations),"relocations_resolved_to_named_symbols":resolved_count,"relocations_by_target_section":grouped},"sections":sections,"data_symbols":data_symbols,"model_anchors":anchors,"bone_table":bone_table,"bone_entries":bone_entries,"skeleton_header":skeleton_header,"candidate_transform_table":candidate_transform_table,"candidate_trs":candidate_trs,"candidate_hierarchy":hierarchy,"candidate_rest_pose":rest_pose,"relocations":relocations,"interpretation_boundary":"Metadata and relocation mapping only; vertex, index, UV, normal, skin-weight and primitive-topology layouts are not decoded."}

def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    try:
        report=probe_elf_object(args.elf.read_bytes())
        with args.output.open("x",encoding="utf-8") as stream: json.dump(report,stream,indent=2,ensure_ascii=False); stream.write("\n")
    except (OSError,ModelFormatError) as exc:
        print("ERROR: "+str(exc),file=sys.stderr); return 1
    print(json.dumps(report["summary"],indent=2)); print("Report: "+str(args.output)); return 0
if __name__=="__main__": raise SystemExit(main())
