import json, struct, tempfile, unittest
from pathlib import Path
from tests.test_ea_model_inspect import _make_elf
from tools.ea_model_probe import probe_elf_object, ModelFormatError
from tools.ea_model_inspect import inspect_model
from tools.resource_import import read_archive_index

class EAModelProbeTests(unittest.TestCase):
    def test_maps_model_anchors_and_relocation_targets(self):
        report=probe_elf_object(_make_elf())
        self.assertEqual(report["summary"]["model_anchor_count"],1)
        self.assertEqual(report["summary"]["bbox_anchor_count"],1)
        self.assertEqual(report["summary"]["bone_anchor_count"],1)
        self.assertEqual(report["summary"]["shape_anchor_count"],1)
        self.assertEqual(report["summary"]["primitive_state_anchor_count"],1)
        self.assertEqual(report["summary"]["relocation_count"],1)
        relocation=report["relocations"][0]
        self.assertEqual(relocation["target_section"],".data")
        self.assertEqual(relocation["target_offset"],4)
        self.assertEqual(relocation["symbol"],"__Bone:::root.root")
        self.assertEqual(relocation["implicit_addend_u32"],0x07060504)
        self.assertEqual(report["summary"]["data_symbol_count"], 6)
        self.assertEqual(report["data_symbols"][0]["name"], "__Bone:::root.root")
        self.assertEqual(report["data_symbols"][0]["binding"], 1)
        self.assertEqual(report["data_symbols"][0]["type"], 1)
        self.assertEqual(report["data_symbols"][0]["next_named_symbol_delta"], 4)
        self.assertIn("vertex",report["interpretation_boundary"])
    def test_resolves_section_relative_relocation_to_exact_bone_symbol(self):
        elf = bytearray(_make_elf())
        section_table = struct.unpack_from("<I", elf, 32)[0]
        data_section_offset = struct.unpack_from("<I", elf, section_table + 40 + 16)[0]
        struct.pack_into("<I", elf, data_section_offset + 4, 4)
        relocation = probe_elf_object(bytes(elf))["relocations"][0]
        self.assertEqual(relocation["resolved_target_symbols_exact"], ["__Bone:::root.root"])

    def test_report_is_json_serializable(self):
        self.assertIn("relocations_by_target_section",json.dumps(probe_elf_object(_make_elf())))
    def test_real_v2cm_object_has_mapped_relocations_when_available(self):
        root=Path(__file__).resolve().parents[1]
        archive=root/"game_data/Def.Jam.Fight.for.NY_PS2/ASSETS/V2CM.VIV"
        if not archive.is_file(): self.skipTest("V2CM.VIV is not included in this checkout")
        _,entries=read_archive_index(archive)
        entry=next(item for item in entries if item.name=="V2CM_B1_01A.o")
        with archive.open("rb") as stream: stream.seek(entry.offset); source=stream.read(entry.size)
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp); wrapped=folder/"model.o"; wrapped.write_bytes(source)
            inspect_model(wrapped,folder/"decoded")
            report=probe_elf_object((folder/"decoded/model.elf").read_bytes())
            self.assertGreater(report["summary"]["model_anchor_count"],0)
            self.assertGreater(report["summary"]["relocation_count"],0)
            self.assertEqual(report["bone_table"]["status"],"verified")
            self.assertEqual(report["bone_table"]["record_count"],13)
            self.assertEqual(report["bone_table"]["last_index"],12)
            self.assertEqual(report["bone_table"]["skeleton_count_field_value"],13)
            self.assertEqual(report["bone_entries"][0]["index"],0)
            self.assertEqual(report["bone_entries"][0]["symbol"],"__Bone:::root.root")
            self.assertEqual(report["skeleton_header"]["raw_words_u32"][2],13)
            self.assertTrue(report["bone_table"]["skeleton_count_matches_bone_records"])
            self.assertEqual(report["bone_table"]["relocations_inside_bone_records"],0)
            self.assertEqual(report["bone_table"]["relocations_inside_skeleton_header_64_bytes"],0)
            trs=report["candidate_trs"]
            self.assertEqual(trs["status"],"candidate_only")
            self.assertTrue(trs["finite"])
            self.assertTrue(trs["unit_quaternions"])
            hierarchy=report["candidate_hierarchy"]
            self.assertEqual(hierarchy["status"],"candidate_verified_by_matrix_relation")
            self.assertEqual(hierarchy["parents_by_bone_index"],[None,0,1,0,0,4,0,0,7,7,9,7,11])
            self.assertLess(max(m["error"] for m in hierarchy["matches"]),1e-3)
            rest=report["candidate_rest_pose"]
            self.assertEqual(rest["status"],"candidate_rest_pose")
            self.assertEqual(len(rest["bones"]),13)
            self.assertLess(rest["max_global_reconstruction_error"],1e-3)
            self.assertIsNone(rest["bones"][0]["parent"])
            self.assertEqual(rest["bones"][2]["parent"],1)
            self.assertTrue(trs["indices_permute_nonroot_bones"])
            self.assertEqual([e["candidate_index"] for e in trs["entries"]],list(range(1,13)))
            self.assertEqual(report["summary"]["relocation_count"],len(report["relocations"]))
if __name__=="__main__": unittest.main()
