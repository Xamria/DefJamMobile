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

- The textured fighter assembly now uses matching V2CM/V2CP texture archives and is being validated in the Godot/Android workflow.
- Latest code head: `a8429757f48490a41d696fbacb095cf0c7a42ca4`.
- Godot workflow run `51346960376` and resource workflow run `51346960380` are queued at the time of this update.
- Do not claim the textured model is in an installable APK until the Android ARM64 job succeeds and its artifact is checked.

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
3. Verify candidate TRS records, matrix ordering and parent hierarchy, then decode VIF skin weights and export a valid skinned model.
4. Decode and validate real motion clips against that skeleton before enabling animation playback.
5. Expand from the base fighter to character-specific models and arena assets.
6. Improve combat behavior and only then broaden multiplayer.

## Safety and validation rules

- Never modify original ISO/VIV/SSH/ELF inputs.
- Do not label a parser probe as a runtime feature.
- Do not label a static T-pose as animated combat.
- Do not merge PR #1 into `main` without explicit user approval.
- Record workflow run IDs, artifact IDs, hashes and the exact tested commit when a build is verified.
