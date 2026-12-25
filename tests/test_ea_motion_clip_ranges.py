import unittest
from tools.ea_motion_clip_ranges import ranges

class MotionRangesTest(unittest.TestCase):
    def test_bounds_and_invalid_directory(self):
        data = bytes(range(100))
        dirs = [{"status": "relocation_backed_directory", "entries": [
            {"name": "test", "data_offset": 4, "name_offset": 20,
             "descriptor_references": [{"word_index": 1, "target_offset": 40},
                                       {"word_index": 2, "target_offset": 70}]}]},
                {"status": "unverified"}]
        result = ranges(data, dirs, [{"section": ".rel.data", "offset": 60}])
        self.assertEqual(len(result), 1)
        refs = result[0]["references"]
        self.assertEqual([(r["start"], r["upper_bound"]) for r in refs], [(40, 60), (70, 100)])
        self.assertEqual(refs[0]["prefix_hex"], data[40:60].hex())

if __name__ == "__main__":
    unittest.main()
