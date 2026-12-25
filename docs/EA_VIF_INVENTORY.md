# EAGL VIF inventory: V2CP_120_0001_C

## Evidence

The CI job `51428538269` completed successfully on commit
`cdfba4fadbaebc6ef93e1089d2ef7bc20c093766`. Its artifact
`defjam-vif-inventory` contains the lossless command inventory generated from
the original `V2CP_2.VIV` entry `V2CP_120_0001_C.o`.

The object contains one model, `__Model:::V2CP_120_0001_C_alpha`, three
microcode program references and seven DMA/VIF draw streams. The probe recorded
257 UNPACK commands:

| VIF format | Count | Observed role clues |
|---|---:|---|
| `0xD` | 48 | Repeated 8-byte-per-element streams; unsigned address `0x004` and signed address `0x040` |
| `0xC` | 61 | Repeated 16-byte-per-element streams; often address `0x07C`; also 16-byte single-element control records |
| `0xE` | 148 | Mostly one-element writes to VU addresses `0x001-0x003` and `0x0B8-0x0BA` |

Most streams have TOPS set. Ten `0xC` commands at address `0x004` have TOPS
clear. Repeated batches show matching element counts across the 8-byte and
16-byte streams, and the 8-byte stream at address `0x040` has a distinct
repeated layout. These patterns are useful for reconstructing the VU vertex
input layout, but are not proof of skinning attributes.

## What this does and does not establish

- The importer previously consumed the 8-byte position-like stream and the
  signed 8-byte UV/slot-like stream, while ignoring other VIF formats.
- The inventory now preserves command offsets, formats, element counts, VU
  addresses, unsigned/TOPS flags, payload sizes, SHA-256 hashes and payload
  prefixes.
- No stream has yet been proven to contain per-vertex bone indices or weights.
  In particular, the 16-byte stream at `0x07C` must not be labelled as skin
  data based only on its size or repetition.
- The single-element writes around `0x0B8-0x0BA` are constant control values
  in the observed batches; they are not evidence of per-vertex influences.

## Next reverse-engineering step

Compare these VIF layouts against additional EAGL objects and their
`__Skeleton:::` / `__Model:::` records. Resolve the microcode's VU memory
layout and identify any matrix palette or influence-index stream before
emitting glTF `JOINTS_0`, `WEIGHTS_0`, or a Godot `Skeleton3D`. Until those
relationships are demonstrated, retain the current static mesh path and do
not synthesize bone weights.
