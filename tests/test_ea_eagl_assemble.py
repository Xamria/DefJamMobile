import tempfile
import unittest
from pathlib import Path

from tools.ea_eagl_assemble import read_glb
from tools.ea_eagl_mesh import Mesh, write_glb


class EaglAssemblyAttributeTests(unittest.TestCase):
    def test_component_reader_preserves_raw_vu_matrix_offsets(self):
        source = Mesh(
            positions=[(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)],
            uvs=[(0.0, 0.0)] * 3,
            normals=[(0.0, 0.0, 1.0)] * 3,
            vu_matrix_offsets=[0, 7, 14],
            indices=[0, 1, 2],
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "component.glb"
            write_glb(path, source, "component")
            decoded = read_glb(path)
        self.assertEqual(decoded.vu_matrix_offsets, [0, 7, 14])
        self.assertEqual(decoded.normals, source.normals)
        self.assertEqual(decoded.positions, source.positions)

    def test_component_without_offsets_gets_explicit_sentinels(self):
        source = Mesh(
            positions=[(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)],
            uvs=[(0.0, 0.0)] * 3,
            normals=[(0.0, 0.0, 1.0)] * 3,
            indices=[0, 1, 2],
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "component.glb"
            write_glb(path, source, "component")
            decoded = read_glb(path)
        self.assertEqual(decoded.vu_matrix_offsets, [0xffffffff] * 3)


if __name__ == "__main__":
    unittest.main()
