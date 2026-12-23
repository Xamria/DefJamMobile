# EA EAGL model object probing

The existing inspector validates RefPack-wrapped ELF32/MIPS ET_REL objects and exports the decoded ELF and raw .data section. The follow-on probe maps named model, bounding-box, primitive-state and skeleton anchors to owning ELF sections, then resolves each relocation target section/offset and referenced symbol.

```sh
python tools/ea_model_inspect.py path/to/V2CM_B1_01A.o build/model-V2CM_B1_01A
python tools/ea_model_probe.py build/model-V2CM_B1_01A/model.elf build/model-V2CM_B1_01A/model_probe.json
```

The JSON report contains bounded hex windows around metadata anchors, relocation records (including implicit or explicit addends where available), and relocation counts grouped by target section. This evidence supports mapping pointer-like fields from __Model::: into referenced geometry data.

## Important limitation

A relocation target is not automatically a vertex or index buffer. The probe does not infer vertex formats, UVs, normals, skin weights, index widths or primitive topology. Those require cross-checking referenced data against model bounds, primitive state and repeatable layouts across independent model objects. Original archives are read-only; reports are written to a new output path.
