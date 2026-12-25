import json
import struct
import tempfile
import unittest
from pathlib import Path

from tools.ea_eagl_mesh import Batch, Mesh, emit_batch, write_glb, export_entry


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

    def test_glb_exports_candidate_skeleton_and_vertex_bindings(self):
        mesh = Mesh(
            positions=[(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)],
            uvs=[(0.0, 0.0)] * 3,
            normals=[(0.0, 0.0, 1.0)] * 3,
            vu_matrix_offsets=[0, 7, 14],
            candidate_blend_weights=[(1, 0, 0, 0), (0.5, 0.5, 0, 0), (0, 1, 0, 0)],
            indices=[0, 1, 2],
        )
        skeleton = {
            "names": ["root", "left_leg", "right_leg"],
            "slot_to_bone": {0: 0, 1: 2, 2: 1},
            "parents": [None, 0, 0],
            "local_matrices": [
                [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
                [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, -1, 0, 1]],
                [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 1, 0, 1]],
            ],
            "inverse_bind_matrices": [
                [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
                [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 1, 0, 1]],
                [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, -1, 0, 1]],
            ],
            "vertex_influences": [
                ((0, 0, 0, 0), (1.0, 0.0, 0.0, 0.0)),
                ((1, 2, 0, 0), (0.5, 0.5, 0.0, 0.0)),
                ((2, 0, 0, 0), (1.0, 0.0, 0.0, 0.0)),
            ],
        }
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "skinned.glb"
            write_glb(path, mesh, "candidate_skin", skeleton)
            data = path.read_bytes()
        json_size, chunk_type = struct.unpack_from("<I4s", data, 12)
        document = json.loads(data[20:20 + json_size])
        primitive = document["meshes"][0]["primitives"][0]
        attrs = primitive["attributes"]
        self.assertIn("JOINTS_0", attrs)
        self.assertIn("WEIGHTS_0", attrs)
        self.assertEqual(len(document["skins"]), 1)
        skin = document["skins"][0]
        self.assertEqual(len(skin["joints"]), 3)
        self.assertIn("inverseBindMatrices", skin)
        self.assertEqual(len(document["nodes"]), 4)
        joints_accessor = document["accessors"][attrs["JOINTS_0"]]
        self.assertEqual((joints_accessor["componentType"], joints_accessor["count"]), (5123, 3))

    def test_real_v2cm_candidate_skeleton_is_not_emitted_as_unverified_skin(self):
        root = Path(__file__).resolve().parents[1]
        v2cm = root / "game_data/Def.Jam.Fight.for.NY_PS2/ASSETS/V2CM.VIV"
        v2cp = root / "game_data/Def.Jam.Fight.for.NY_PS2/ASSETS/V2CP_2.VIV"
        if not v2cm.is_file() or not v2cp.is_file():
            self.skipTest("Original PS2 VIV archives are not included")
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            cm_glb = temp / "cm.glb"
            cp_glb = temp / "cp.glb"
            cm_summary = export_entry(v2cm, "V2CM_B1_01A.o", cm_glb)
            cp_summary = export_entry(v2cp, "V2CP_120_0001_C.o", cp_glb)
            def document(path):
                data = path.read_bytes()
                json_size = struct.unpack_from("<I", data, 12)[0]
                return json.loads(data[20:20 + json_size])
            cm_document = document(cm_glb)
            cp_document = document(cp_glb)
        cm = cm_summary["candidate_skeleton"]
        cp = cp_summary["candidate_skeleton"]
        self.assertEqual(cm["status"], "candidate_hierarchy_exported_no_skin")
        self.assertEqual(cm["bone_count"], 13)
        self.assertEqual(len(cm["names"]), 13)
        self.assertEqual(len(cm["observed_palette_slots"]), 30)
        self.assertEqual(cm["vertex_joint_mapping"], "unresolved")
        self.assertNotIn("skins", cm_document)
        self.assertNotIn("JOINTS_0", cm_document["meshes"][0]["primitives"][0]["attributes"])
        self.assertNotIn("WEIGHTS_0", cm_document["meshes"][0]["primitives"][0]["attributes"])
        self.assertEqual(cp["status"], "not_exported")
        self.assertNotIn("skins", cp_document)
        self.assertNotIn("JOINTS_0", cp_document["meshes"][0]["primitives"][0]["attributes"])
        self.assertNotIn("WEIGHTS_0", cp_document["meshes"][0]["primitives"][0]["attributes"])


if __name__ == "__main__":
    unittest.main()
