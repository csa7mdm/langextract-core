# langextract-core v0.4.0 Academic & Multilingual Benchmarks

## 1. AraFinNews In-Process PyO3 & Ablation (25 Arabic Financial Clauses)
- **Corpus:** `30497` Unicode chars, `25` queries
- **In-Process PyO3 (`langextract_core.align_snippets`):** `10.703 ms` median (`11.883 ms` p95, `10.485 ms` min) | Matched: `25/25`
- **Method Breakdown:** `{"fuzzy": 25}`
- **Ablation — Exact-Only (`threshold=1.0`, still with Arabic norm):** `0/25`
- **Ablation — Full Engine (`threshold=0.75` + Arabic norm + Ukkonen):** `25/25`
- **Ablation — Repeated-Mention `used_spans` Distinct Spans:** `2/2`

## 2. ARCD & XQuAD Cross-Lingual Grounding Evaluation
| Dataset | Samples | langextract-core (PyO3) | Median ms | RapidFuzz | Median ms | difflib | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| ARCD (Arabic) | 80 | 80/80 | 0.0178 | 80/80 | 0.0141 | 80/80 | 0.1808 |
| XQuAD (Arabic) | 69 | 69/69 | 0.0156 | 69/69 | 0.0148 | 69/69 | 0.1545 |
| XQuAD (English) | 69 | 69/69 | 0.0128 | 69/69 | 0.0093 | 69/69 | 0.1247 |
