import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.ea_model_batch_probe import probe_archives


class EAModelBatchProbeTests(unittest.TestCase):
    def test_real_models_across_v2cm_and_v2cp_archives(self):
        root = Path(__file__).resolve().parents[1]
        assets = root / "game_data/Def.Jam.Fight.for.NY_PS2/ASSETS"
        archives = [assets / "V2CM.VIV", assets / "V2CP_2.VIV"]
        if not all(path.is_file() for path in archives):
            self.skipTest("V2CM.VIV and V2CP_2.VIV are not both included")

        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "batch-probe"
            result = probe_archives(
                archives, output, max_candidates=1000, max_models=4
            )
            self.assertEqual(result["archives"], 2)
            self.assertGreaterEqual(result["model_objects_probed"], 2)
            self.assertGreater(result["relocations_mapped"], 0)
            probed_archives = {
                item["archive"]
                for item in result["results"]
                if item["model_objects_probed"] > 0
            }
            self.assertEqual(probed_archives, {"V2CM.VIV", "V2CP_2.VIV"})
            self.assertTrue((output / "batch_model_probe.json").is_file())
            comparison = next(item for item in result["skeleton_comparisons"] if item["bone_count"] == 94)
            self.assertEqual(comparison["model_count"], 4)
            self.assertTrue(comparison["same_ordered_bone_symbols"])
            self.assertTrue(comparison["same_raw_skeleton_header"])
            self.assertTrue(comparison["same_interstitial_word_3_candidates"])
            comparison_13 = next(
                item for item in result["skeleton_comparisons"]
                if item["bone_count"] == 13
            )
            self.assertTrue(comparison_13["same_interstitial_word_3_candidates"])
            for archive_result in result["results"]:
                for model in archive_result["models"]:
                    report_path = output / model["report"]
                    report = json.loads(report_path.read_text(encoding="utf-8"))
                    if archive_result["archive"] == "V2CP_2.VIV":
                        self.assertEqual(report["bone_table"]["status"], "verified")
                        self.assertEqual(report["bone_table"]["record_count"], 94)
                        self.assertEqual(report["bone_table"]["first_index"], 0)
                        self.assertEqual(report["bone_table"]["last_index"], 93)
                        self.assertEqual(report["bone_table"]["skeleton_count_field_value"], 94)
                        self.assertEqual(len(report["bone_entries"]), 94)
                        self.assertEqual(report["bone_entries"][0]["symbol"], "__Bone:::root.root")
                        self.assertEqual(report["bone_entries"][-1]["symbol"], "__Bone:::root.R_foot_eff")
                        self.assertEqual(report["skeleton_header"]["raw_words_u32"][2], 94)
                        self.assertTrue(report["bone_table"]["skeleton_count_matches_bone_records"])
                        self.assertEqual(report["bone_table"]["relocations_inside_bone_records"], 0)
                        self.assertEqual(report["bone_table"]["relocations_inside_skeleton_header_64_bytes"], 0)
                        candidate = report["candidate_transform_table"]
                        self.assertEqual(candidate["status"], "repeatable_candidate_pattern")
                        self.assertEqual(candidate["matrix_count"], 94)
                        self.assertEqual(candidate["matrix_start_offset"], report["bone_table"]["skeleton_anchor_offset"] + 64)
                        self.assertEqual(candidate["matrix_stride_bytes"], 112)
                        self.assertEqual(candidate["matrix_size_bytes"], 64)
                        self.assertEqual(candidate["interstitial_record_count"], 93)
                        self.assertTrue(candidate["all_matrix_words_finite_f32"])
                        self.assertTrue(candidate["all_matrix_word_15_values_equal_one"])
                        self.assertTrue(candidate["interstitial_word_11_is_permutation_1_to_n_minus_1"])
                        self.assertTrue(candidate["interstitial_word_3_values_in_range"])
                        self.assertEqual(len(candidate["interstitial_records"]), 93)
                        self.assertTrue(all(len(item["words_u32"]) == 12 for item in candidate["interstitial_records"]))
                        self.assertEqual(
                            candidate["interstitial_word_3_self_reference_count"]
                            + candidate["interstitial_word_3_non_self_reference_count"],
                            93,
                        )
                        word_3_map = {
                            item["bone_symbol"]: item["word_3_candidate_symbol"]
                            for item in candidate["interstitial_word_3_candidate_entries"]
                        }
                        self.assertEqual(
                            word_3_map["__Bone:::root.L_hipbone_eff"],
                            "__Bone:::root.L_hipbone",
                        )
                        self.assertEqual(
                            word_3_map["__Bone:::root.L_leg_eff"],
                            "__Bone:::root.L_leg2",
                        )
                        self.assertEqual(
                            word_3_map["__Bone:::root.Blink"],
                            "__Bone:::root.HeadBones",
                        )
                    if model["entry_name"] == "V2CM_B1_01A.o":
                        self.assertEqual(report["bone_table"]["status"], "verified")
                        self.assertEqual(report["bone_table"]["record_count"], 13)
                        self.assertEqual(report["bone_table"]["skeleton_count_field_value"], 13)
                        self.assertEqual(report["bone_table"]["relocations_inside_bone_records"], 0)
                        self.assertEqual(report["bone_table"]["relocations_inside_skeleton_header_64_bytes"], 0)
                        candidate = report["candidate_transform_table"]
                        self.assertEqual(candidate["status"], "repeatable_candidate_pattern")
                        self.assertEqual(candidate["matrix_count"], 13)
                        self.assertEqual(candidate["matrix_stride_bytes"], 112)
                        self.assertEqual(candidate["matrix_size_bytes"], 64)
                        self.assertEqual(candidate["interstitial_record_count"], 12)
                        self.assertTrue(candidate["interstitial_word_11_is_permutation_1_to_n_minus_1"])
                        self.assertTrue(candidate["interstitial_word_3_values_in_range"])
                        self.assertEqual(len(candidate["interstitial_records"]), 12)
                        self.assertTrue(all(len(item["words_u32"]) == 12 for item in candidate["interstitial_records"]))
                        self.assertEqual(
                            candidate["interstitial_word_3_self_reference_count"]
                            + candidate["interstitial_word_3_non_self_reference_count"],
                            12,
                        )
                        word_3_map = {
                            item["bone_symbol"]: item["word_3_candidate_symbol"]
                            for item in candidate["interstitial_word_3_candidate_entries"]
                        }
                        self.assertEqual(
                            word_3_map["__Bone:::root.Head"],
                            "__Bone:::root.Chest",
                        )
                    data_path = output / report["source"]["data_section_file"]
                    data = data_path.read_bytes()
                    self.assertEqual(len(data), report["source"]["data_section_size"])
                    self.assertEqual(
                        hashlib.sha256(data).hexdigest(),
                        report["source"]["data_section_sha256"],
                    )

    def test_refuses_existing_output_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "existing"
            output.mkdir()
            with self.assertRaises(FileExistsError):
                probe_archives([], output)


if __name__ == "__main__":
    unittest.main()
