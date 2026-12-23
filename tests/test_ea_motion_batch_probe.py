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
        probed = {item["name"]: item for item in result["objects"]}
        for stem in (
            "N0607_A", "N0607_B", "N0683_A",
            "N0683_B", "N06E4_A", "N06E4_B",
        ):
            self.assertIn(stem, probed)
            item = probed[stem]
            self.assertEqual(item["relocation_count"], 42)
            self.assertEqual(item["relocation_type_counts"], {"2": 42})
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
