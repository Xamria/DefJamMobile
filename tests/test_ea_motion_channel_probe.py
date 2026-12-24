import unittest
from pathlib import Path

from tools.ea_motion_channel_probe import candidate_u16_time_arrays, probe_motion_channels


class EAMotionChannelProbeTests(unittest.TestCase):
    def test_monotonic_u16_arrays_require_zero_origin_and_minimum_length(self):
        data = bytes(426) + (b"".join((value).to_bytes(2, "little") for value in (0, 7, 16, 23, 32, 48, 60, 89)))
        arrays = candidate_u16_time_arrays(data)
        self.assertEqual(len(arrays), 1)
        self.assertEqual(arrays[0]["offset"], 426)
        self.assertEqual(arrays[0]["key_count"], 8)
        self.assertEqual(arrays[0]["maximum"], 89)

    def test_real_blazin_clips_expose_repeated_candidate_time_arrays(self):
        root = Path(__file__).resolve().parents[1]
        motion = root / "game_data/DEFJAM_STAGE02_FORMAT_ANALYSIS/extracted_big_containers/MOTION/BLAZIN.VIV.contents"
        mnl = motion / "blazin.mnl"
        if not mnl.is_file():
            self.skipTest("BLAZIN motion sample files are not included")
        for stem in ("N0607_A", "N0607_B", "N0683_A", "N0683_B"):
            ord_path = motion / f"{stem}.ord"
            orl_path = motion / f"{stem}.orl"
            if not all(path.is_file() for path in (ord_path, orl_path)):
                continue
            with self.subTest(stem=stem):
                result = probe_motion_channels(mnl, ord_path, orl_path)
                arrays = result["candidate_time_arrays"]
                self.assertGreater(len(arrays), 0)
                self.assertTrue(all(item["minimum"] == 0 for item in arrays))
                self.assertTrue(all(item["key_count"] >= 8 for item in arrays))
                self.assertTrue(all(item["maximum"] > 0 for item in arrays))
                self.assertIn("bank_directory", result)
                self.assertIn("unverified", result["interpretation_boundary"])

    def test_real_base00_exposes_candidate_arrays_without_claiming_channel_semantics(self):
        root = Path(__file__).resolve().parents[1]
        motion = root / "game_data/DEFJAM_STAGE02_FORMAT_ANALYSIS/extracted_big_containers/MOTION/BASE00.VIV.contents"
        mnl = motion / "base00.mnl"
        ord_path = motion / "base00.ord"
        orl_path = motion / "base00.orl"
        if not all(path.is_file() for path in (mnl, ord_path, orl_path)):
            self.skipTest("BASE00 motion sample files are not included")
        result = probe_motion_channels(mnl, ord_path, orl_path)
        self.assertGreater(len(result["candidate_time_arrays"]), 0)
        self.assertIn("unverified", result["interpretation_boundary"])


if __name__ == "__main__":
    unittest.main()
