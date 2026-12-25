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
  any row denotes. The real-model test now also fixes representative first
  offsets and table values: `0/[0.5000002384, 0.5, 0, 0]`,
  `0/[0.5000007153, 0.5000002384, 0, 0]`,
  `7/[0.5000004768, 0.5, 0, 0]` and
  `0/[0.5000002384, 0.5000007153, 0, 0]` in sample order. These values look
  like normalized pairs but remain unlabeled table data. Resource workflow
  `51580860224` passed on commit
  `e1387cd7b9ee4868982f08bf7488abbc05a98bdc` and emitted artifact ID
  `17766440494`, `defjam-vif-slot-candidate-references`, from
  `build/vif-slot-candidates/`.
  Downloaded report SHA-256 values:
  `V2CM_B1_01A.json` `42a1a7ffa7e43c4c1938399c1bb5fa8e26f05985e443865da257fa3c6cbb64a0`,
  `V2CM_B1_07A.json` `9346eb3c8787a27cc1adec4a8279b17786e3a830499709ceecf127179fc2bc9d`,
  `V2CM_M1_01A.json` `7d09d5535e7dd9db3c0215f4a49df0a8b95ed7da1b2092584a472171fb0682d7`,
  `V2CP_120_0001_C.json` `ba8a5279f3751ce329b4c163b1820fbe1a9494a01d4bda708f654dd97c18832b`.
- The same resource run `51580860224` passed the complete resource-import test
  job and generated `defjam-skin-binding-probes` (artifact ID `17765472217`).
  Those real-object reports again show 30, 30, 29 and 30 palette slots against
  13, 13, 13 and 94 candidate bones, with every `binding_status` still
  `unresolved_joint_ids`. The reports do not establish which actual bones the
  candidate table values address.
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
- A new manual Godot/Android workflow run `51580650591` built commit
  `92b0e829c91fc7ba1aaa2ceb0dee37ad38bd18af`. Its `prepare-fighter` and
  `android-arm64` jobs succeeded; APK artifact `17765867759`
  (`DefJamMobile-Android-ARM64-debug`) was downloaded and SHA-256 verified as
  `44ffd4b719a6c1019fcbb865ff05240f5546bde9ac162a9fd90f87bad3a57867`.
  The Godot `validate` job also succeeded, so the complete run passed. The APK
  contains the imported `DefJam_DefaultMale_TPose` scene asset, but remains a
  static assembled fighter rather than a skinned or animated fighter. No
  physical-device test was performed.
- Automatic push/pull-request runs `51579786115`, `51579792651` and
  `51579792593` ended `action_required` without jobs. Manual-dispatch resource
  run `51580860224` passed and produced the VIF and skin-binding artifacts
  above; manual-dispatch Godot/Android run `51580650591` also passed. PR #1 is
  still open and unmerged; its current status-check rollup is empty.
- Do not claim animation playback or physical-device combat from current evidence.

#### VIF context comparison (artifact 17766440494)

- Added `tools/ea_vif_context_compare.py` to compare candidate rows across draw contexts. On the four real reports, equal numeric slots have different candidate rows in 24/30 (B1_01A), 24/29 (M1_01A), 25/30 (B1_07A), and 25/30 (V2CP) cases, rounding rows to 4 decimal places. First-three-component sum error is at most 0.0000152. This rules out treating the numeric slot alone as a globally unique row of weights; it does not identify bone IDs or prove the rows are weights. Reproduce by extracting the artifact and running `python tools/ea_vif_context_compare.py <reports...>`. The script was run against the downloaded reports; no new Android build or skinning claim.

### Temporal ordering caveat (supersedes earlier bounded-row interpretation)

An additional audit of artifact 17766440494 found that the batch-only table
selection can choose a table uploaded *after* the auxiliary command in the
same batch. In V2CP_120_0001_C, 271 of 933 auxiliary records have no preceding
candidate table within the same draw, and 171 more select a different table
when ordered by (batch_index, stream_offset). All three V2CM samples have zero
such records. These are static command-order observations, not proof of VU
memory contents or absence of a prior upload across draws. The earlier
V2CP row/weight conclusions must not be treated as verified. Investigate
cross-draw state and VIF execution semantics before changing exporter binding.
Reproduce with `tools/ea_vif_temporal_audit.py` on the four artifact JSONs.
The script and synthetic tests are committed; no new CI result is claimed.

### First-draw boundary check

The first draw of V2CP_120_0001_C has its first V4-32 auxiliary
stream before the first absolute V4-32 table upload: the latter begins
at flattened stream offset 1204. In the three V2CM samples the first
draw's first absolute table starts at offset 4. Thus carrying a table
from a previous draw alone cannot explain the initial V2CP draw without
additional evidence about initial VU state or the actual execution order.
The JSON draw list is collected from object symbols, not a runtime trace;
its order must not be assumed to be execution order. No skin binding is
confirmed by this observation. Next capture all VIF commands and DMA
provenance, including omitted external references, and inspect the
microcode/initialization path before interpreting VU memory.

### VIF command trace tooling

Added `tools/ea_vif_command_trace.py` to inventory all commands returned by
the existing VIF parser, including non-UNPACK commands and kicks, with
offsets and payload fingerprints. Added synthetic tests in
`tests/test_ea_vif_command_trace.py`. This is a flattened-stream tool, not
a DMA provenance tracer or VU emulator; it inherits the existing parser's
limitations (including cycle/mask handling). It has not yet been run on
real streams or verified by CI. The earlier candidate-table observations
remain unconfirmed. Next: integrate trace with real DMA extraction, retain
external references and execution ordering, then examine microcode.

### Opt-in real command trace

The resource probe now accepts `--command-trace`, and the resource workflow
requests a V2CP trace and uploads it as `defjam-vif-command-trace`. This
includes command offsets, opcodes, immediates and payload fingerprints for
commands recognized by the existing parser. It does not simulate VU execution or prove skinning. The workflow change is committed at
`5ff8690cde02fff84a2680f9a2e7c3e43a0b9199`; no run was returned for
that commit at the time of this check. Manual resource workflow dispatch may
be needed. Next inspect the real trace for STCYCL, STMASK, STMOD, BASE/OFFSET
and microcode calls, and interpret VU memory only after validation. Synthetic trace tests are present but not yet verified by CI.

### DMA provenance (unverified on real data)
Added tools/ea_dma_provenance.py and synthetic tests. The opt-in VIF trace
now compares the strict DMA reconstruction with the existing stream and
records source offsets and tag offsets for commands. Unresolved relocations
and invalid ranges are reported rather than silently skipped. This does not
establish runtime draw order, VU state or bone mapping. Commits:
7d5433e251252907d04483ceef137441a0aeffa9,
db68ebd0dd6a025b6069f5ccf35789b814ce5b7b,
7e5d0bd125174859870654a7e86f8ffe76fb1f47.
Validation: resource CI run 51661642859 succeeded at commit
6fb3ba9013d295af8f0bc38e79e31033eea61196. Artifact
17798218868 (defjam-vif-command-trace) contains seven V2CP draws:
four strict DMA streams match the existing flattening; three fail bounds
checks (offsets 0x3cf0, 0xac70, 0xe180). These failures must not be
treated as valid VIF streams. Added first-tag and relocation diagnostics
in commit 48108e64498ab88afb43318572ff6a4a3ff2f769, pending CI.
Next: determine whether the failing chains are false-positive draw
discovery or unresolved runtime references; then inspect microcode and
VU state on validated streams.

## Not implemented yet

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

### Validated DMA geometry and VIF summaries (2026-12-25)

- Resource run 51696069679 succeeded on 79f8a1b74687b9f31e6075a4d64b39f449f7ff56. Strict DMA validation rejects invalid candidate chains before geometry export. V2CP_120_0001_C now has 801 vertices, 808 triangles and 4 draws (previously 933/941/7). V2CP_121_0001_C and 121_0002_C have 1300/1254 and 1320/1240 vertices/triangles. V2CP_120_9999_C has no validated drawable chains. Artifact 17812358857.
- Godot/Android run 51696069690 succeeded (prepare, validate, android-arm64). APK artifact 17813423351, DefJamMobile-debug.apk, 28011207 bytes, SHA-256 0a0d3c00a2b1d9c2738b3d4ca801c314ebfd30dcc19abae32c35c6e9352301a8. Static fighter, no device verification for this build.
- Subsequent commits 6d192116c8d61884cb3f170fd00c35a8301c25a3, 10493922443e0db3f9e6ee94afb7d1109095e81f, 6487bfe8b3022c139faadccf72a967e2ce107f84 make DMA provenance unconditional and exclude invalid draws from VIF summaries and temporal audit. Expected validated V2CP_120 auxiliary count 801, with 189 lacking a preceding table and 171 differing from batch-only selection. New changes await CI verification. No confirmed bone mapping or animation.

### Validated VIF filtering (CI confirmed)

- Resource tests run 51726874605 and Godot/Android run 51726874537 succeeded on e47de63f1c77b77fd5bd35d47011e4945b99c336. Android artifact 17826475362 contains DefJamMobile-debug.apk (28011207 bytes), SHA-256 5e6f97c733813563acd66e92915bd1768cfdd6f10fc312fe6171772df03bf934. Device testing not yet performed.
- Downloaded slot-reference artifact 17824669349. Verified strict provenance filtering yields V2CP_120: 801 records, 189 without preceding table, 171 different from batch-only selection. V2CM B1_01A, M1_01A, B1_07A: 473, 490, 487 records respectively, zero missing or changed. This is static ordering, not proven VU execution or bone binding. The three invalid V2CP draws remain in diagnostics, not summaries.

### Motion payload range tracing

Added tools/ea_motion_clip_ranges.py and a synthetic test. The tool bounds
candidate descriptor targets by known relocation offsets and fingerprints
those ranges. These are upper bounds, not confirmed clip lengths. Not yet
run on original motion data or verified by CI. No original animation playback
or new APK is established by this change. Next: run on BLAZIN motion pairs,
compare candidate ranges and identify channel and skeleton semantics.
