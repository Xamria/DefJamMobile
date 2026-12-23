# EA EAGL model object probing

The inspector validates RefPack-wrapped ELF32/MIPS ET_REL objects and exports the decoded ELF and raw `.data` section. The single-object probe maps named model, bounding-box, primitive-state and skeleton anchors to owning ELF sections, then resolves each relocation target section/offset and referenced symbol.

```sh
python tools/ea_model_inspect.py path/to/V2CM_B1_01A.o build/model-V2CM_B1_01A
python tools/ea_model_probe.py build/model-V2CM_B1_01A/model.elf build/model-V2CM_B1_01A/model_probe.json
```

The batch probe indexes multiple BIGF/BIG4 archives, examines RefPack-wrapped `.o` entries, and writes one JSON evidence report per model object plus a summary. It also exports each selected ELF `.data` section as a separate binary file with its size and SHA-256 recorded in the report. These are analysis outputs, not modified archive contents.

```sh
python tools/ea_model_batch_probe.py build/eagl-model-probes \
  game_data/Def.Jam.Fight.for.NY_PS2/ASSETS/V2CM.VIV \
  game_data/Def.Jam.Fight.for.NY_PS2/ASSETS/V2CP_2.VIV \
  --max-candidates 1000 --max-models 4
```

## Multi-object evidence collected

CI run [#51289154376](https://github.com/Xamria/DefJamMobile/actions/runs/51289154376) examined real objects from both `V2CM.VIV` and `V2CP_2.VIV`:

- 8 model objects probed (4 from each archive), with 639 relocations mapped and no decode/parse failures in the selected objects.
- All 639 observed relocations target `.data`; the sampled objects use MIPS `R_MIPS_32` relocations (type 2) in `.rel.data`.
- Each of the 8 reports contains a `__Model:::` and a `__BBOX:::` anchor. The probe now also records bone, skeleton, EAGL shape, primitive-state and morph anchors, and resolves exact section-relative references to named symbols when the offsets match exactly.
- Four V2CP examples show a verified bone-record pattern: 94 `__Bone:::` symbols occupy contiguous 16-byte records; each record begins with its ordinal index `0..93`, and the remaining three 32-bit words are zero in these samples. All four V2CP objects have the exact same ordered 94 bone-symbol names and identical 16-word skeleton-header snapshots. The batch report now calculates and records these cross-object comparisons. The first record begins 32 bytes after `__BBOX:::`, and `__Skeleton:::` begins exactly after the 94 records (`__BBOX + 0x600`). The 32-bit field at `__Skeleton::: + 8` also equals the bone count (94). The same pattern holds for the 13-bone `V2CM_B1_01A.o` object (`__BBOX + 32` through `__Skeleton:::`), whose skeleton header count is 13. The probe now checks the 16-byte stride, ordinal sequence, zeroed trailing words, `__BBOX` offset, immediate `__Skeleton` boundary and skeleton header count rather than merely assuming a layout. This establishes a bone metadata/index table, not parent hierarchy, bind transforms or skin weights. A further repeatable pattern is now recorded separately as `candidate_transform_table`: starting at `__Skeleton::: + 0x40`, each of the 13-bone V2CM and 94-bone V2CP samples contains exactly N bounded 64-byte blocks of 16 finite little-endian float32 values at a 0x70-byte stride. Word 15 of each block is 1.0. The 48-byte gaps between successive blocks each contain 12 raw words; the final word in those N-1 gaps is a permutation of `1..N-1` in all six samples. The candidate report preserves the offsets, stride, matrix count and raw permutation values. Word 3 (zero-based) in each 48-byte gap is an in-range reference into the bone-symbol table in all six samples. Some entries point to another named bone, for example `L_hipbone_eff -> L_hipbone`, `L_leg_eff -> L_leg2`, and `Blink -> HeadBones`; many entries point to the same ordinal as the current record. That mixture is a useful candidate bone-reference field, but it is not sufficient to call the field a parent index: it may encode a parent for some control/effector bones and a self-reference or another bone binding for others. The probe now exports every raw 12-word interstitial record and the resolved word-3 candidate labels, without assigning parent-child semantics. The final bone has no corresponding 48-byte interstitial record in this layout. Matrix coordinate convention, matrix meaning (local/global/inverse-bind) and the remaining interstitial field semantics are still unestablished.
- The V2CP examples have `.data` sizes of 59,040, 62,640 and 63,344 bytes respectively; their `__Model:::` anchors are near the end of `.data`. The exact anchor offsets, relocation records and SHA-256-verified raw `.data` sections are preserved in the artifact.

The JSON reports include bounded hex windows around metadata anchors, a machine-checked `bone_table`, an ordered `bone_entries` map (ordinal, symbol name, `.data` offset and four raw words), a raw 16-word `skeleton_header` snapshot, relocation records, and relocation counts grouped by target section. They also export every named symbol defined in `.data` as `data_symbols`, including its section-relative value, declared size, ELF binding/type nibbles and distance to the next named symbol at a greater offset. This preserves the local symbol map around model/skeleton anchors without assigning semantics to anonymous gaps or treating symbol boundaries as object-layout proof. The batch summary groups verified skeletons by bone count and reports whether ordered symbol maps, raw header snapshots and candidate word-3 reference arrays are identical across the selected objects. The probe also counts relocations whose targets fall inside the bone-record table or the first 64 bytes of the skeleton header; all six verified V2CM/V2CP samples have zero such relocation targets. This is an observation about these samples, not proof that all runtime bone data is relocation-free. The header snapshot is deliberately not assigned field meanings except for the independently validated count at byte offset `+8`. For ELF `SHT_REL`, the probe records the implicit addend from the target section; for `SHT_RELA`, it records the explicit addend from the relocation entry.

## Important limitation

A relocation target is not automatically a vertex or index buffer. The probe does not infer vertex formats, UVs, normals, skin weights, index widths or primitive topology. The observed `PT_TRIANGLESTRIP` strings are primitive-state metadata and do not by themselves prove the layout of an index buffer. Those layouts still require cross-checking referenced data against model bounds, primitive state and repeatable patterns across independent objects.

Original archives are read-only; reports are written to a new output path.
