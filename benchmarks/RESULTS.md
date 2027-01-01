# Alignment benchmark

Median wall time over 3 runs on win32, Python 3.12.11. Each deterministic mixed Arabic/English corpus uses 50 snippets (13 exact, 13 whitespace-normalized, 12 fuzzy, 12 missing).

CLI timings include startup, UTF-8 encoding, I/O and JSON decoding. The difflib baseline builds a row index and scores candidates with SequenceMatcher.ratio() on rows sharing the rarest query token. The Rust core searches token windows across the full source with Levenshtein. All timed runs are checked against the expected spans outside the timing window.

| Corpus (UTF-8 bytes) | Rust CLI (ms) | Python difflib (ms) | difflib / CLI | PyO3 (ms) | difflib / PyO3 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 100,000 | 42.219 | 13.018 | 0.31× | 13.034 | 1.00× |
| 1,000,000 | 128.525 | 124.597 | 0.97× | 101.313 | 1.23× |

## v0.4.0 Academic & Multilingual Benchmarks (`PyO3` In-Process)
Full details and ablation in [`V040_ACADEMIC_BENCHMARKS.md`](V040_ACADEMIC_BENCHMARKS.md):
- **AraFinNews (25 Arabic financial clauses, 30,497 chars):** `10.703 ms` median (`11.883 ms` p95), `25/25` matched (`0/25` exact-only ablation vs `25/25` full engine).
- **ARCD (Arabic, 80 samples):** `80/80` matched in `0.0178 ms` median vs `0.1808 ms` `difflib` (`10.16x` faster).
- **XQuAD (Arabic, 69 samples):** `69/69` matched in `0.0156 ms` median vs `0.1545 ms` `difflib` (`9.90x` faster).
- **XQuAD (English, 69 samples):** `69/69` matched in `0.0128 ms` median vs `0.1247 ms` `difflib` (`9.74x` faster).
