# Stage 2 — Deep Pass 01

- Files scanned: **32,455**
- Total file bytes: **5,933,187,848**
- Elapsed seconds: **47.27**
- XML files examined: **930**; valid XML: **42**
- Audio-format candidates: **1315**
- Unknown binary candidates: **1170**
- Read/analysis errors: **0**

## Signature families

- `REFPACK`: 23,353
- `SHPS_AT_6`: 5,609
- `UNKNOWN_BINARY_OR_CUSTOM`: 1,170
- `EA_AUDIO_SCHL_CANDIDATE`: 1,159
- `BIG_CONTAINER`: 749
- `ELF`: 98
- `MPC_CANDIDATE`: 93
- `EA_AUDIO_ABKC_CANDIDATE`: 88
- `EA_AUDIO_BNKL_CANDIDATE`: 66
- `XML_OR_TEXT_CANDIDATE`: 56
- `SHPS_AT_0`: 10
- `TEXT_BY_EXTENSION_ONLY`: 2
- `SONY_VAG`: 2

## Important limitations

- Signature classification is preliminary, not proof of a complete format specification.
- Audio markers were searched only in the first 256 KiB of each candidate.
- XML files larger than 16 MiB were not parsed.
- Unknown binary files are grouped by extension, header prefix and sample characteristics; no structure is declared decoded without validation.
- Existing ELF and BIGF/BIG4 validation artifacts were not modified.
