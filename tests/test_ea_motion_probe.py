import unittest
from pathlib import Path

from tools.ea_motion_probe import probe_motion_pair


class EAMotionProbeTests(unittest.TestCase):
    def test_base00_unwrapped_elf_and_counted_name_list(self):
        root = Path(__file__).resolve().parents[1]
        motion = (
            root
            / "game_data/DEFJAM_STAGE02_FORMAT_ANALYSIS/extracted_big_containers/MOTION"
            / "BASE00.VIV.contents"
        )
        paths = [motion / "base00.mnl", motion / "base00.ord", motion / "base00.orl"]
        if not all(path.is_file() for path in paths):
            self.skipTest("BASE00 motion sample files are not included")

        result = probe_motion_pair(*paths)
        self.assertEqual(result["mnl"]["status"], "counted_ascii_name_list")
        self.assertEqual(result["mnl"]["declared_name_count"], 709)
        self.assertEqual(result["mnl"]["parsed_name_count"], 709)
        self.assertTrue(result["mnl"]["count_matches"])
        self.assertFalse(result["ord"]["wrapped_refpack"])
        self.assertFalse(result["orl"]["wrapped_refpack"])
        self.assertTrue(result["ord"]["standalone_elf_header_present"])
        self.assertEqual(result["combined_elf"]["elf_class"], 32)
        self.assertEqual(result["combined_elf"]["machine"], 8)
        section_names = {item["name"] for item in result["combined_elf"]["sections"]}
        self.assertIn(".data", section_names)
        self.assertIn(".symtab", section_names)
        self.assertIn(".rel.data", section_names)
        self.assertEqual(result["combined_elf"]["summary"]["relocation_count"], 27527)
        self.assertEqual(result["combined_elf"]["summary"]["data_section_size"], 2197792)
        self.assertTrue(result["combined_elf"]["animation_bank_symbols"])
        self.assertEqual(len(result["combined_elf"]["animation_bank_data_windows"]), 1)
        self.assertGreater(result["combined_elf"]["animation_bank_data_windows"][0]["window_size"], 0)
        self.assertEqual(
            sum(result["combined_elf"]["relocation_symbol_index_counts"].values()),
            27527,
        )
        self.assertEqual(result["combined_elf"]["relocation_sections"][".rel.data"]["count"], 27527)
        self.assertEqual(result["combined_elf"]["relocation_implicit_addend_summary"]["count"], 27527)
        self.assertEqual(result["combined_elf"]["relocation_implicit_addend_summary"]["invalid_target_count"], 0)
        self.assertFalse(result["orl"]["wrapped_refpack"])
        self.assertGreater(result["orl"]["decoded_size"], 0)

    def test_blazin_refpack_wrapped_motion_pair(self):
        root = Path(__file__).resolve().parents[1]
        motion = (
            root
            / "game_data/DEFJAM_STAGE02_FORMAT_ANALYSIS/extracted_big_containers/MOTION"
            / "BLAZIN.VIV.contents"
        )
        paths = [motion / "blazin.mnl", motion / "N0607_A.ord", motion / "N0607_A.orl"]
        if not all(path.is_file() for path in paths):
            self.skipTest("BLAZIN motion sample files are not included")

        result = probe_motion_pair(*paths)
        self.assertEqual(result["mnl"]["status"], "opaque_variant")
        self.assertTrue(result["ord"]["wrapped_refpack"])
        self.assertGreater(result["ord"]["decoded_size"], 52)
        self.assertTrue(result["orl"]["wrapped_refpack"])
        self.assertGreater(result["orl"]["decoded_size"], 0)
        self.assertEqual(result["combined_elf"]["elf_class"], 32)
        self.assertEqual(result["combined_elf"]["machine"], 8)
        self.assertEqual(result["combined_elf"]["summary"]["relocation_count"], 42)
        self.assertEqual(result["combined_elf"]["summary"]["data_section_size"], 10464)
        self.assertEqual(result["combined_elf"]["relocation_implicit_addend_summary"]["count"], 42)
        self.assertEqual(result["combined_elf"]["relocation_implicit_addend_summary"]["invalid_target_count"], 0)
        self.assertTrue(result["combined_elf"]["animation_bank_symbols"])
        self.assertEqual(len(result["combined_elf"]["animation_bank_data_windows"]), 1)
        self.assertEqual(
            sum(result["combined_elf"]["relocation_symbol_index_counts"].values()),
            42,
        )
        self.assertIn("does not decode keyframes", result["interpretation_boundary"])


if __name__ == "__main__":
    unittest.main()
