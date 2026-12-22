# EA EAGL model object inspection

Def Jam character assets in `ASSETS/V2CM.VIV` and `ASSETS/V2CP_*.VIV`
contain RefPack-wrapped `.o` objects. After RefPack decompression, the
character objects examined so far are ELF32 little-endian MIPS relocatable
objects (ET_REL, machine 8), not ordinary host object files.

The inspector validates that envelope and preserves the raw `.data` section:

```sh
python tools/ea_model_inspect.py path/to/V2CM_B1_01A.o build/model-V2CM_B1_01A
```

Outputs:
- `model.elf`: decoded ELF object;
- `model_data.bin`: raw `.data` section;
- `ea_model_manifest.json`: section table, symbol table, relocation records,
  and counts for bones, skeletons, models, bounding-box symbols, EAGL texture
  shape references, primitive states, morph symbols and microcode symbols.

## Confirmed object evidence

The inspected `V2CM_B1_01A.o` contains named `__Bone:::` entries, a
`__Skeleton:::root` symbol, `__Model:::` and `__BBOX:::` symbols, EAGL
texture-shape and primitive-state references, and skin-related EAGL microcode
symbols. A character object from `V2CP_0.VIV` also contains a large named bone
set including fingers, eyes, jaw, hair, shoulders, arms and legs.

These symbols establish that the objects carry skeletal/model metadata and
references to rendering resources. They do **not** by themselves establish the
layout of vertex/index buffers, UV coordinates, skin weights, or triangle
strips. The inspector deliberately exports the raw section and reports those
references without claiming to produce a mesh.

## Next decoding boundary

The next stage must map the `__Model:::` data and its relocations to the
underlying geometry streams, then validate vertex positions, normals, UVs,
bone indices/weights and primitive topology against known model bounds and
EAGL draw-state symbols. Only after those checks should a glTF/GLB or Godot
mesh exporter be added.
