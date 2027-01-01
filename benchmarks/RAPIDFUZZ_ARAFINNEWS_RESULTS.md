# AraFinNews Head-to-Head: langextract-core vs RapidFuzz vs Python difflib

- **Corpus:** 25 real `ArabicNLP-UK/AraFinNews` articles (`30,497` Unicode chars, `55,358` UTF-8 bytes)
- **Queries:** `25` real Arabic financial clauses with simulated LLM orthographic normalization
- **`langextract-core.exe` CLI (incl. OS process spawn):** `53.9 ms` median | Matched: `25/25`
- **`RapidFuzz` C++ indexed baseline (in-process, no Arabic normalizer):** `9.43 ms` median | Matched: `25/25`
- **Python `difflib` indexed baseline (in-process):** `829.92 ms` median | Matched: `25/25`

> **Honest Engineering Note:** `RapidFuzz` runs in-process in C++ without process spawn overhead, whereas `langextract-core.exe` includes Windows process spawn + JSON I/O overhead while adding built-in Arabic orthographic folding (`أ/إ/آ->ا`, `ة->ه`, `ى->ي`, tashkeel stripping) and `used_spans` deduplication.
