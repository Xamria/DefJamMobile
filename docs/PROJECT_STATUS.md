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
- `tools/ea_eagl_mesh.py` can export that candidate as glTF `JOINTS_0`,
  `WEIGHTS_0`, joints and inverse-bind matrices. This file format export is
  tested, but the VIF palette-slot-to-bone mapping and moving deformation remain
  unconfirmed. V2CP 94-bone hierarchy remains `partial_ambiguous`; V2CP exports
  are deliberately not assigned a skin.
- `tools/ea_motion_channel_probe.py` exposes reproducible candidate monotonic
  u16 arrays and bank-directory descriptors for real BLAZIN clips. A real
  `N0607_A` probe found five arrays (75 keys at offset 426 and 32 keys at offsets
  652/784/956/1088), all from 0 to 375. This is not a confirmed 30-fps timebase,
  keyframe channel, interpolation mode or bone transformation.
- Four real BLAZIN clips (`N0607_A`, `N0607_B`, `N0683_A`, `N0683_B`) pass the
  repeated-array test. The real BASE00 sample is also probed for the same
  candidate array shape. The 54-test local suite passes, including real V2CM
  candidate-skin export and V2CP static-only boundary checks. A fresh commit/CI/APK
  is still pending after these implementation changes.
- Latest previously verified CI head: `a07fbd0d712ed8e4c755191d047ecb6308e4d466`;
  resource run `51508412218` and Android run `51508412230` succeeded. The
  previous APK SHA-256 was `9ad531ae6e0e18c389a6854e2897461b8a0d61945c209ab947f3cff4bd5d8cf6`.
- New implementation head: `d4846e8cad1b572661b4976ad76feca117386cb4`.
  Push-triggered resource run `51525372805` and extended-research run
  `51525372621` ended in `action_required` before jobs started; no new APK or
  new CI success is claimed for this head.
- Do not claim animation playback or physical-device combat from current evidence.

### Not implemented yet

- EAGL vertex skin weights and runtime Skeleton3D/skin binding.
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
