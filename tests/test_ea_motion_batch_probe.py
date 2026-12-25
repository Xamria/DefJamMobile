import unittest
from pathlib import Path

from tools.ea_motion_batch_probe import probe_motion_batch


class EAMotionBatchProbeTests(unittest.TestCase):
    def test_probes_all_named_blazin_objects_and_pairs(self):
        root = Path(__file__).resolve().parents[1]
        motion = (
            root
            / "game_data/DEFJAM_STAGE02_FORMAT_ANALYSIS/extracted_big_containers/MOTION"
            / "BLAZIN.VIV.contents"
        )
        mnl = motion / "blazin.mnl"
        if not mnl.is_file():
            self.skipTest("BLAZIN motion resources are not included")

        result = probe_motion_batch(mnl, motion)
        self.assertEqual(result["summary"]["mnl_name_count"], 164)
        self.assertEqual(result["summary"]["unique_name_count"], 164)
        self.assertEqual(result["summary"]["ab_pair_group_count"], 82)
        self.assertEqual(result["summary"]["complete_ab_pair_count"], 82)
        self.assertEqual(result["summary"]["incomplete_ab_pair_count"], 0)
        self.assertEqual(result["summary"]["objects_probed"], 162)
        self.assertEqual(result["summary"]["objects_missing"], 2)
        self.assertEqual(result["summary"]["objects_with_errors"], 0)
        self.assertEqual(
            {item["name"] for item in result["missing"]},
            {"N06I0_A", "N06I0_B"},
        )
        self.assertEqual(result["summary"]["objects_with_expected_bank_anchor"], 162)
        self.assertEqual(result["summary"]["objects_with_five_relocation_linked_labels"], 162)
        self.assertEqual(result["summary"]["objects_with_local_data_section_symbol"], 162)
        self.assertEqual(result["summary"]["objects_with_all_addends_in_bounds"], 162)
        self.assertEqual(result["summary"]["objects_with_exactly_one_zero_addend"], 162)
        self.assertEqual(result["summary"]["objects_with_tail_anchor_triplet"], 162)
        for item in result["objects"]:
            targets = item["relocation_targets"]
            self.assertEqual(targets[-3]["implicit_addend"], 64)
            self.assertEqual(targets[-1]["implicit_addend"], 76)
            self.assertEqual(targets[0]["offset_from_data_end"], 12)
            self.assertEqual(targets[1]["offset_from_data_end"], 16)
            self.assertEqual(targets[2]["offset_from_data_end"], 24)
        self.assertEqual(
            result["summary"]["relocation_count_distribution"],
            {"39": 59, "42": 103},
        )
        self.assertEqual(
            result["summary"]["pair_relocation_count_distribution"],
            {"42/42": 40, "39/42": 18, "39/39": 18, "42/39": 5, "missing/missing": 1},
        )
        self.assertEqual(result["summary"]["data_section_offset_distribution"], {"64": 162})
        self.assertEqual(result["summary"]["ord_minus_data_size_distribution"], {"64": 162})
        self.assertEqual(
            result["summary"]["orl_decoded_size_distribution"],
            {"752": 59, "768": 103},
        )
        self.assertEqual(result["summary"]["data_section_size_min"], 5280)
        self.assertEqual(result["summary"]["data_section_size_max"], 56368)
        probed = {item["name"]: item for item in result["objects"]}
        for stem in (
            "N0607_A", "N0607_B", "N0683_A",
            "N0683_B", "N06E4_A", "N06E4_B",
        ):
            self.assertIn(stem, probed)
            item = probed[stem]
            self.assertEqual(item["relocation_count"], 42)
            self.assertEqual(item["relocation_type_counts"], {"2": 42})
            self.assertEqual(len(item["relocation_targets"]), 42)
            self.assertEqual(len(item["animation_bank_window_hex"]), 192)
            self.assertEqual(len(item["data_section_prefix_hex"]), 256)
            self.assertEqual(len(item["embedded_name_labels"]), 5)
            self.assertEqual(
                [label["suffix"] for label in item["embedded_name_labels"]],
                ["d", "f", "h", "s", "t"],
            )
            symbol = item["relocation_symbol_metadata"][0]
            self.assertEqual(symbol["type"], 3)
            self.assertEqual(symbol["section_name"], ".data")
        self.assertEqual(
            result["summary"]["objects_probed"]
            + result["summary"]["objects_missing"]
            + result["summary"]["objects_with_errors"],
            164,
        )


if __name__ == "__main__":
    unittest.main()
