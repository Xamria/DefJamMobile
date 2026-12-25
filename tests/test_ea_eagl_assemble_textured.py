import json
import struct
import tempfile
import unittest
from pathlib import Path

from tools.ea_eagl_assemble_textured import write_textured_glb
from tools.ea_eagl_mesh import Mesh, write_glb


class TexturedAssemblyMetadataTests(unittest.TestCase):
    def test_textured_assembly_keeps_raw_vu_offsets_and_candidate_slots(self):
        mesh = Mesh(
            positions=[(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)],
            normals=[(0.0, 0.0, 1.0)] * 3,
            uvs=[(0.0, 0.0)] * 3,
            vu_matrix_offsets=[0, 7, 203],
            candidate_blend_weights=[(1, 0, 0, 0), (0.5, 0.5, 0, 0), (0.25, 0.75, 0, 0)],
            indices=[0, 1, 2],
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "part.glb"
            texture = root / "texture.png"
            output = root / "fighter.glb"
            write_glb(source, mesh, "part")
            texture.write_bytes(b"\x89PNG\r\n\x1a\nminimal-test-image")
            write_textured_glb(output, [(source, texture)])
            raw = output.read_bytes()

        json_size, chunk_type = struct.unpack_from("<I4s", raw, 12)
        self.assertEqual(chunk_type, b"JSON")
        document = json.loads(raw[20:20 + json_size])
        primitive = document["meshes"][0]["primitives"][0]
        attrs = primitive["attributes"]
        binary = raw[20 + json_size + 8:]
        def read_uints(name):
            accessor = document["accessors"][attrs[name]]
            view = document["bufferViews"][accessor["bufferView"]]
            return struct.unpack_from("<" + "I" * accessor["count"], binary, view.get("byteOffset", 0))
        blend = document["accessors"][attrs["_EA_CANDIDATE_BLEND_WEIGHTS"]]
        self.assertEqual((blend["type"], blend["count"]), ("VEC4", 3))
        view = document["bufferViews"][blend["bufferView"]]
        self.assertEqual(struct.unpack_from("<12f", binary, view.get("byteOffset", 0)),
                         (1, 0, 0, 0, 0.5, 0.5, 0, 0, 0.25, 0.75, 0, 0))
        self.assertEqual(read_uints("_EA_VU_MATRIX_OFFSET"), (0, 7, 203))
        self.assertEqual(read_uints("_EA_VU_MATRIX_SLOT"), (0, 1, 29))


if __name__ == "__main__":
    unittest.main()
