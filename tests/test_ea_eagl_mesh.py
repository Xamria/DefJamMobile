import json
import struct
import tempfile
import unittest
from pathlib import Path

from tools.ea_eagl_mesh import Batch, Mesh, emit_batch, write_glb


class EaglMeshAuxAttributeTests(unittest.TestCase):
    def test_decodes_source_normals_and_preserves_vu_matrix_offsets(self):
        batch = Batch(
            pos16=struct.pack("<" + "H" * 12,
                              0, 0, 0, 0, 32768, 0, 0, 0,
                              0, 32768, 0, 0),
            vertex_aux=b"".join(
                struct.pack("<3fI", 0.0, 0.0, 2.0, offset)
                for offset in (0, 7, 14)
            ),
            count=3,
        )
        mesh = Mesh()
        emit_batch(batch, (1.0, 1.0, 1.0), (0.0, 0.0, 0.0), mesh,
                   blend_table=[(1, 0, 0, 0), (0.5, 0.5, 0, 0)])
        self.assertEqual(mesh.vu_matrix_offsets, [0, 7, 14])
        self.assertEqual(mesh.candidate_blend_weights, [(1, 0, 0, 0), (0.5, 0.5, 0, 0), (0, 0, 0, 0)])
        self.assertEqual(mesh.normals, [(0.0, 0.0, 1.0)] * 3)
        self.assertEqual(len(mesh.positions), 3)
        self.assertEqual(len(mesh.indices), 3)

    def test_glb_exports_raw_vu_matrix_offsets_as_custom_attribute(self):
        mesh = Mesh(
            positions=[(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)],
            uvs=[(0.0, 0.0)] * 3,
            normals=[(0.0, 0.0, 1.0)] * 3,
            vu_matrix_offsets=[0, 7, 14],
            candidate_blend_weights=[(1, 0, 0, 0), (0.5, 0.5, 0, 0), (0, 1, 0, 0)],
            indices=[0, 1, 2],
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "mesh.glb"
            write_glb(path, mesh, "test")
            data = path.read_bytes()
        self.assertEqual(data[:4], b"glTF")
        json_size, chunk_type = struct.unpack_from("<I4s", data, 12)
        self.assertEqual(chunk_type, b"JSON")
        document = json.loads(data[20:20 + json_size])
        accessor_index = document["meshes"][0]["primitives"][0]["attributes"]["_EA_VU_MATRIX_OFFSET"]
        accessor = document["accessors"][accessor_index]
        self.assertEqual(accessor["componentType"], 5125)
        self.assertEqual(accessor["count"], 3)
        self.assertEqual(accessor["type"], "SCALAR")
        attrs = document["meshes"][0]["primitives"][0]["attributes"]
        blend_accessor = document["accessors"][attrs["_EA_CANDIDATE_BLEND_WEIGHTS"]]
        self.assertEqual((blend_accessor["count"], blend_accessor["type"]), (3, "VEC4"))
        slot_accessor = document["accessors"][attrs["_EA_VU_MATRIX_SLOT"]]
        self.assertEqual(slot_accessor["componentType"], 5125)
        self.assertEqual(slot_accessor["count"], 3)
        slot_view = document["bufferViews"][slot_accessor["bufferView"]]
        slot_values = struct.unpack_from("<3I", data[20 + json_size + 8:], slot_view.get("byteOffset", 0))
        self.assertEqual(slot_values, (0, 1, 2))


if __name__ == "__main__":
    unittest.main()
