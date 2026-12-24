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
        base_symbols = result["combined_elf"]["relocation_symbol_metadata"]
        self.assertEqual(len(base_symbols), 1)
        self.assertEqual(base_symbols[0]["type"], 3)
        self.assertEqual(base_symbols[0]["binding"], 0)
        self.assertEqual(base_symbols[0]["section_name"], ".data")
        self.assertTrue(result["combined_elf"]["animation_bank_symbols"])
        directory = result["combined_elf"]["animation_bank_directory"][0]
        self.assertEqual(directory["status"], "relocation_backed_directory")
        self.assertEqual(directory["header_words"][:2], [28, 3545])
        self.assertEqual(len(directory["entries"]), 3545)
        self.assertEqual(len(result["combined_elf"]["animation_bank_data_windows"]), 1)
        self.assertGreater(result["combined_elf"]["animation_bank_data_windows"][0]["window_size"], 0)
        self.assertEqual(
            sum(result["combined_elf"]["relocation_symbol_index_counts"].values()),
            27527,
        )
        self.assertEqual(result["combined_elf"]["relocation_sections"][".rel.data"]["count"], 27527)
        addends = result["combined_elf"]["relocation_implicit_addend_summary"]
        self.assertEqual(addends["count"], 27527)
        self.assertEqual(addends["invalid_target_count"], 0)
        self.assertEqual(addends["zero_count"], 1)
        self.assertEqual(addends["unique_value_count"], 23260)
        self.assertEqual(addends["minimum_value"], 0)
        self.assertEqual(addends["maximum_value"], 2183576)
        self.assertEqual(addends["values_below_data_section_size"], 27527)
        self.assertEqual(addends["most_common_values"][0], {"value": 32376, "count": 570})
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
        self.assertEqual(result["mnl"]["status"], "counted_ascii_name_list")
        self.assertTrue(result["mnl"]["wrapped_refpack"])
        self.assertEqual(result["mnl"]["decoded_size"], 1320)
        self.assertEqual(result["mnl"]["declared_name_count"], 164)
        self.assertEqual(result["mnl"]["parsed_name_count"], 164)
        self.assertTrue(result["mnl"]["count_matches"])
        self.assertEqual(result["mnl"]["unique_name_count"], 164)
        self.assertEqual(result["mnl"]["duplicate_name_count"], 0)
        self.assertEqual(result["mnl"]["ab_pair_group_count"], 82)
        self.assertEqual(result["mnl"]["complete_ab_pair_count"], 82)
        self.assertEqual(result["mnl"]["incomplete_ab_pair_count"], 0)
        self.assertEqual(result["mnl"]["names_without_ab_suffix"], 0)
        self.assertIn("N0607_A", result["mnl"]["names"])
        self.assertIn("N0607_B", result["mnl"]["names"])
        self.assertEqual(result["mnl"]["first_names"][:4], [
            "N06L4_A", "N06L4_B", "N06N9_A", "N06N9_B"
        ])
        self.assertEqual(result["mnl"]["last_names"][-4:], [
            "N07H4_A", "N07H4_B", "N07H7_A", "N07H7_B"
        ])
        self.assertTrue(result["ord"]["wrapped_refpack"])
        self.assertGreater(result["ord"]["decoded_size"], 52)
        self.assertTrue(result["orl"]["wrapped_refpack"])
        self.assertGreater(result["orl"]["decoded_size"], 0)
        self.assertEqual(result["combined_elf"]["elf_class"], 32)
        self.assertEqual(result["combined_elf"]["machine"], 8)
        self.assertEqual(result["combined_elf"]["summary"]["relocation_count"], 42)
        self.assertEqual(result["combined_elf"]["summary"]["data_section_size"], 10464)
        directory = result["combined_elf"]["animation_bank_directory"][0]
        self.assertEqual(directory["status"], "relocation_backed_directory")
        self.assertEqual(directory["header_words"][:2], [28, 5])
        self.assertEqual({r["name"] for r in directory["entries"]},
                         {"N0607_A_" + s for s in "dfhst"})
        self.assertTrue(all(0 <= r["data_offset"] < 10464 for r in directory["entries"]))
        addends = result["combined_elf"]["relocation_implicit_addend_summary"]
        self.assertEqual(addends["count"], 42)
        self.assertEqual(addends["invalid_target_count"], 0)
        self.assertEqual(addends["zero_count"], 1)
        self.assertEqual(addends["unique_value_count"], 38)
        self.assertEqual(addends["minimum_value"], 0)
        self.assertEqual(addends["maximum_value"], 10404)
        self.assertEqual(addends["values_below_data_section_size"], 42)
        self.assertEqual(addends["most_common_values"][0], {"value": 428, "count": 4})
        self.assertTrue(result["combined_elf"]["animation_bank_symbols"])
        self.assertEqual(len(result["combined_elf"]["animation_bank_data_windows"]), 1)
        data_evidence = result["combined_elf"]["data_section_evidence"]
        self.assertEqual(data_evidence["size"], 10464)
        self.assertEqual(len(data_evidence["full_hex"]), 10464 * 2)
        self.assertEqual(len(result["combined_elf"]["relocation_target_windows"]), 42)
        self.assertEqual(
            sum(result["combined_elf"]["relocation_symbol_index_counts"].values()),
            42,
        )
        relocation_symbols = result["combined_elf"]["relocation_symbol_metadata"]
        self.assertEqual(len(relocation_symbols), 1)
        self.assertEqual(relocation_symbols[0]["symbol_index"], 1)
        self.assertEqual(relocation_symbols[0]["name"], "")
        self.assertEqual(relocation_symbols[0]["type"], 3)
        self.assertEqual(relocation_symbols[0]["binding"], 0)
        self.assertEqual(relocation_symbols[0]["section_index"], 1)
        self.assertEqual(relocation_symbols[0]["section_name"], ".data")
        self.assertEqual(relocation_symbols[0]["value"], 0)
        self.assertEqual(relocation_symbols[0]["reference_count"], 42)
        labels = result["combined_elf"]["embedded_name_labels"]
        self.assertEqual([item["suffix"] for item in labels], ["d", "f", "h", "s", "t"])
        self.assertEqual([item["offset"] for item in labels], [14, 24, 34, 44, 54])
        self.assertEqual(
            [item["name"] for item in labels],
            ["N0607_A_d", "N0607_A_f", "N0607_A_h", "N0607_A_s", "N0607_A_t"],
        )
        self.assertTrue(all(item["referenced_by_relocation"] for item in labels))
        self.assertIn("does not decode keyframes", result["interpretation_boundary"])


    def test_additional_blazin_clip_pairs_are_valid_split_elf_objects(self):
        root = Path(__file__).resolve().parents[1]
        motion = (
            root
            / "game_data/DEFJAM_STAGE02_FORMAT_ANALYSIS/extracted_big_containers/MOTION"
            / "BLAZIN.VIV.contents"
        )
        for stem in ("N0607_B", "N0683_A", "N0683_B", "N06E4_A", "N06E4_B"):
            with self.subTest(stem=stem):
                paths = [motion / "blazin.mnl", motion / f"{stem}.ord", motion / f"{stem}.orl"]
                if not all(path.is_file() for path in paths):
                    self.skipTest(f"Additional BLAZIN sample {stem} is not included")
                result = probe_motion_pair(*paths)
                elf = result["combined_elf"]
                self.assertEqual(elf["elf_class"], 32)
                self.assertEqual(elf["endianness"], "little")
                self.assertEqual(elf["machine"], 8)
                self.assertGreater(elf["summary"]["relocation_count"], 0)
                self.assertGreater(elf["summary"]["data_section_size"], 0)
                addends = elf["relocation_implicit_addend_summary"]
                self.assertEqual(addends["count"], elf["summary"]["relocation_count"])
                self.assertEqual(addends["invalid_target_count"], 0)
                self.assertEqual(
                    addends["values_below_data_section_size"],
                    addends["count"],
                )
                self.assertTrue(elf["animation_bank_symbols"])
                labels = elf["embedded_name_labels"]
                self.assertEqual([item["suffix"] for item in labels], ["d", "f", "h", "s", "t"])
                self.assertEqual([item["offset"] for item in labels], [14, 24, 34, 44, 54])
                self.assertTrue(all(item["referenced_by_relocation"] for item in labels))


if __name__ == "__main__":
    unittest.main()
