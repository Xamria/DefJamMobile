# DefJamMobile project ledger

This file is the persistent project status source of truth. Update it when a milestone changes; do not infer completion from chat history.

## Repository state

- Repository: `Xamria/DefJamMobile`
- Active branch: `feature/resource-import-pipeline`
- Pull request: #1, open and unmerged
- `main` remains unchanged.
- Original PS2 archives are read-only inputs. Generated meshes, textures, manifests and APKs are build outputs; do not overwrite or delete source archives.

## Current milestone: original PS2 fighter geometry in the Android runtime

### Completed and evidenced

- Read-only BIGF/BIG4 resource indexing and RefPack/SHPS extraction.
- Verified EA type-2 8bpp texture decoding with supported RGBA8888 palette variants.
- ELF32/MIPS EAGL object and relocation inspection.
- Independent EAGL geometry path implemented in `tools/ea_eagl_mesh.py`: internal ELF relocations, model geometry references, DMA source chains, VIF UNPACK batches and triangle-strip indices.
- Real model export: `V2CP_120_0001_C.o` decoded to a GLB with 933 vertices and 941 triangles.
- V2CM library scan exported 40 drawable model components.
- A static full-body T-pose assembly was produced from original torso, lower body, hands, head, neck and shoe meshes. The verified untextured assembly had 1,417 vertices and 1,248 triangles (artifact from workflow run 51345852475).
- VIV texture scan successfully extracted 42 supported V2CM textures and 1,892 supported V2CP_2 textures (resource workflow run 51346012806, artifact 17669070721).
- Runtime scene now loads a generated fighter GLB when present; procedural geometry remains only as a fallback. Player color markers remain separate so imported texture materials are preserved.

### In progress / not yet verified

- In 13-bone `V2CM_TEMPLATE.o` and `V2CM_B1_01A.o`, the matrix/TRS candidate has a
  reproducible `candidate_verified_by_matrix_relation` hierarchy and
  `candidate_rest_pose`. These are two real object reports, not proof of
  fighter-wide slot binding or confirmed deformation.
- Real VIF palette/weight probes now cover `V2CM_B1_01A.o`,
  `V2CM_B1_07A.o`, `V2CM_M1_01A.o` and `V2CP_120_0001_C.o`:
  `tools/ea_skin_binding_probe.py` and
  `tests/test_ea_skin_binding_probe.py` verify 30, 30, 29 and 30 observed
  palette slots respectively, with finite, normalized candidate weight rows.
  The 13-bone V2CM hierarchy has fewer bones than palette slots; the 94-bone
  V2CP hierarchy remains `partial_ambiguous`. None of these samples exposes
  confirmed joint IDs, so slot-to-bone binding and deformation are unresolved.
- A separate structural check in `tools/ea_vif_probe.py` now resolves each
  V4-32 UNPACK at VU address `0x7c` to the latest applicable V4-32 UNPACK at
  address `0x04`, per VIF kick batch. On the four real models above, all 473,
  487, 490 and 933 auxiliary records respectively have a fourth component
  divisible by 7 and resolve to an in-bounds row of that candidate table.
  `tests/test_ea_vif_probe.py::test_candidate_table_persists_across_batches_and_is_replaced`
  verifies batch persistence/replacement, and
  `test_real_models_have_bounded_vif_table_references` repeats the relation on
  the original archives. The output retains each source VIF stream/payload
  byte offset, raw qword offset, derived row, and row values. This confirms an
  offset-to-table-row relationship only; it does **not** establish that the
  table contains skin weights, that its rows are bone matrices, or which bones
  any row denotes. The workflow now emits four detailed reports in the
  `defjam-vif-slot-candidate-references` artifact; that artifact is awaiting a
  run for the current changes.
- Runtime cross-reference work on
  `game_data/Def.Jam.Fight.for.NY_PS2/NORG_ENG.00` (SHA-256
  `94699df30afb3a775ce1f51421d07f3b7e5f39110672121e38f1267a53d2b02d`)
  found code references to `CAnimationBank::_InitData.m_pDynamicLoader`,
  animation-bank null/missing-data errors, animation-zero-length errors and a
  `CSkeleton ERROR : already initialized` label. The routine referencing the
  skeleton error has three allocation paths sized as `count * 12 * 4` bytes
  (48 bytes per element); this is a transform-storage candidate, not proof of
  matrix meaning, bone ordering or a connection to VIF slots. `NORG_ENG.00` is
  stripped, and its relation to the boot executable and the meaning of its
  serializer/helper calls remain unresolved. No motion decoder or playback
  semantics are claimed from these references.
- The exporter was corrected: candidate hierarchy nodes and raw VIF
  matrix-slot/weight attributes may be exported, but real models do **not**
  receive glTF `skins`, `JOINTS_0` or `WEIGHTS_0` unless explicit validated
  per-vertex joint influences are supplied. A synthetic exporter test still
  exercises the glTF skin structure; it is not evidence of real-game skinning.
  `tests/test_ea_eagl_mesh.py` verifies the real V2CM candidate export has no
  unverified skin. The local full test suite passes 55 tests; the new probe
  changes pass locally on `9f2072e84cbb69d6835ed7cb3a80f881fecf6ed8`.
  Resource workflow runs `51535867946` (push) and `51535874102`
  (pull_request) ended `action_required` before any job ran, so no remote test
  result or probe artifact is claimed for this commit. Reproducible report
  outputs were generated locally under
  `/tmp/defjam-skin-binding-9f2072e8/`; the workflow's corresponding artifact
  path is `build/skin-binding/`.
- `tools/ea_motion_channel_probe.py` exposes reproducible candidate monotonic
  u16 arrays and bank-directory descriptors for real BLAZIN clips. A real
  `N0607_A` probe found five arrays (75 keys at offset 426 and 32 keys at offsets
  652/784/956/1088), all from 0 to 375. This is not a confirmed 30-fps timebase,
  keyframe channel, interpolation mode or bone transformation.
- Four real BLAZIN clips (`N0607_A`, `N0607_B`, `N0683_A`, `N0683_B`) pass the
  repeated-array test. The real BASE00 sample is also probed for the same
  candidate array shape. Channel meaning, keyframe semantics, timebase,
  interpolation and bone transforms remain unconfirmed; there is no original
  animation playback.
- Previous implementation head `d4846e8cad1b572661b4976ad76feca117386cb4`:
  resource tests `51525372805` and extended research `51525372621` succeeded.
  A subsequent resource test run `51525488965` succeeded on
  `b9bf5a23ad9323aaa2efd46432971f4937316be3`.
- Android validation/build run `51533861518` succeeded on commit
  `b9bf5a23ad9323aaa2efd46432971f4937316be3`. Its ARM64 debug APK artifact
  (`DefJamMobile-Android-ARM64-debug`, artifact ID `17747352747`) was downloaded
  and SHA-256 verified as
  `55da7ace8101fe64f166b327a6552da9f593a8583774e7431ec0b84ac46e35a0`.
  This verifies that commit's static fighter Android build only.
- Current implementation commit
  `9f2072e84cbb69d6835ed7cb3a80f881fecf6ed8` passed Godot validation and the
  ARM64 build in workflow run `51535909788`. APK artifact
  `DefJamMobile-Android-ARM64-debug` (artifact ID `17747751912`) was downloaded;
  SHA-256 is
  `1c49eabe0720ce0651cac78ce00ea01b777d6ebd09314bc59cd533d3f984421e`.
  It still packages the static assembled fighter, not verified skinning or
  original animation. The physical-device combat test remains unperformed.
- Do not claim animation playback or physical-device combat from current evidence.

### Not implemented yet

- Confirmed VIF slot-to-bone IDs, correct real-data skin weights, rest/deformed
  pose comparisons and runtime Skeleton3D/skin binding.
- Original motion clip decoding, keyframe/timebase/channel semantics and animation playback.
- Character-specific complete outfits/heads and verified texture-to-material mapping beyond the current base model.
- Original arena/environment import.
- Full original combat moves, collision/throw/weapon systems and campaign.
- Online multiplayer. Local two-player input prototype exists, but physical two-controller testing is still required.

## Next execution order

1. Complete Godot import and Android ARM64 build of the textured static fighter; inspect the APK artifact.
2. Verify texture orientation/material mapping and in-game scale/ground placement.
3. Resolve VIF blend slots to actual bone indices and validate skinning against the candidate rest pose; export a skinned model.
4. Decode and validate real motion clips against that skeleton before enabling animation playback.
5. Expand from the base fighter to character-specific models and arena assets.
6. Improve combat behavior and only then broaden multiplayer.

## Safety and validation rules

- Never modify original ISO/VIV/SSH/ELF inputs.
- Do not label a parser probe as a runtime feature.
- Do not label a static T-pose as animated combat.
- Do not merge PR #1 into `main` without explicit user approval.
- Record workflow run IDs, artifact IDs, hashes and the exact tested commit when a build is verified.
