---
title: 'langextract-core: Deterministic Token-Boundary Character-Offset Alignment for Multilingual LLM Extraction'
tags:
  - Rust
  - Python
  - natural language processing
  - information extraction
  - multilingual
  - Arabic
  - CJK
authors:
  - name: Ahmed Mustafa
    orcid: 0009-0008-4703-9689
    corresponding: true
    affiliation: 1
affiliations:
  - name: Maqam, Cairo, Egypt
    index: 1
date: 01 January 2027
bibliography: paper.bib
---

# Summary

Structured information extraction with Large Language Models (LLMs) requires grounding generated entity strings back to exact `(start_char, end_char)` intervals in source documents. `langextract-core` is an open-source, zero-unsafe Rust (`#![forbid(unsafe_code)]`) alignment engine exposed to Python via PyO3 ABI3 bindings and a standalone CLI (`v0.4.0`, Apache-2.0). It combines Unicode scalar (`char`) offset tracking, Arabic orthographic normalization, CJK character-level segmentation, FNV-1a pre-hashed token inverted indexing, and a two-stage bit-parallel filtering cascade prior to token-aligned Levenshtein scoring. On the repository's 1 MB synthetic benchmark (`win32`, `N=3` median), `langextract-core` completes alignment in `99.8 ms` via PyO3 (`153.8x` faster than `google/langextract 1.7.2` at `15,348.1 ms`) while preserving identical recall (`38/38`). On real-world in-process `PyO3` benchmarks (`v0.4.0`), it matches `25/25` `AraFinNews` clauses in `10.703 ms` median (`11.883 ms` p95) and achieves `9.74x` to `10.16x` speedups over Python `difflib` on `ARCD` (`80/80` in `0.0178 ms`) and `XQuAD` (`69/69` Arabic in `0.0156 ms`, `69/69` English in `0.0128 ms`).

# Statement of need

Grounding LLM-extracted spans to exact source character offsets is essential for legal, clinical, and financial auditing pipelines where shifted or hallucinated citations invalidate downstream verification. Pure-Python sequence aligners such as `google/langextract` [@google_langextract] evaluate fuzzy similarity across thousands of candidate windows using `difflib`-style dynamic programming, incurring multi-second latencies on megabyte-scale documents.

Multilingual corpora introduce two additional failure modes. First, indexing raw UTF-8 bytes or UTF-16 code units instead of Unicode scalar values (`char` indices) causes interval drift across diacritized Arabic, CJK scripts, and emoji. Second, LLMs routinely normalize Arabic *hamza* forms (`أ`, `إ`, `آ` to `ا`), strip *tashkeel* diacritics, or conflate *ta marbuta* (`ة`/`ه`) and *alef maqsura* (`ى`/`ي`), causing exact-matchers to miss valid citations when source documents preserve full orthography. Researchers and practitioners need a deterministic, memory-safe, drop-in alignment core that handles multilingual scripts without sacrificing auditability.

# State of the field

Approximate string matching and q-gram filtering build on Ukkonen's q-gram distance lower bounds [@ukkonen1992], Myers' bit-parallel edit-distance algorithm [@myers1999], and Navarro's approximate matching taxonomy [@navarro2001]. General-purpose C++ and Python libraries such as `RapidFuzz` [@bachmann_rapidfuzz] and Python's standard `difflib` accelerate pairwise string similarity, but do not natively combine Unicode scalar offset tracking, Arabic orthographic folding [@habash2010; @darwish2014], CJK unigram segmentation, and `used_spans` interval-overlap deduplication for repeated mentions. `langextract-core` integrates these components into a single deterministic pipeline with both Python wheel and standalone CLI targets.

# Software design

`langextract-core` is structured as a `#![forbid(unsafe_code)]` Rust workspace with zero third-party network dependencies and optional PyO3 C-FFI bindings (`src/python.rs`):

- **Unicode-safe tokenization and normalization:** Source text is segmented into tokens retaining exact Unicode scalar (`char`) start and end indices. Arabic characters (`\u0600-\u06FF`) undergo *alef* folding, *tashkeel* and *tatweel* removal, and `ة -> ه` / `ى -> ي` normalization; CJK scripts without whitespace delimiters are tokenized at character granularity.
- **FNV-1a inverted index and overlap tracking:** Tokens are pre-hashed via FNV-1a inside an identity hasher for fast `HashMap` lookups, while a `used_spans` interval registry prioritizes non-overlapping matches for repeated entity mentions.
- **Two-stage bit-parallel filtering:** Candidate windows pass a 64-kilobit Ukkonen trigram bitmap (`[u64; 1024]`) and a 512-bit pigeonhole trigram filter (`[u64; 8]`) before token-aligned Levenshtein scoring (`score_start`), preserving zero false negatives over token-aligned spans.
- **Empirical scope, ablation, and limitations:** In a `N=30` (`5` warmups) diverse multilingual + adversarial no-match evaluation (`1 MB` Arabic/English/CJK), `langextract-core` achieved `14/16` exact span recall and `4/4` adversarial rejection, while exposing CLI process-spawn overhead (`1,400.29 ms` CLI median vs `126.01 ms` in-process `difflib`) on zero-overlap fallback queries. Eliminating process-spawn via `PyO3` (`v0.4.0`, `benchmarks/bench_v040_academic.py`) yields `10.703 ms` median (`11.883 ms` p95) on 25 `AraFinNews` clauses (`30,497` chars, `25/25` matched; ablation: `0/25` at `fuzzy_threshold=1.0` vs `25/25` at `0.75`, and `2/2` distinct `used_spans` on repeated mentions), `80/80` in `0.0178 ms` on `ARCD` (vs `0.1808 ms` `difflib`), `69/69` in `0.0156 ms` on `XQuAD-AR` (vs `0.1545 ms`), and `69/69` in `0.0128 ms` on `XQuAD-EN` (vs `0.1247 ms`).

# Research impact statement

`langextract-core` provides a reproducible, citable foundation for multilingual LLM grounding research, archived with a Zenodo DOI (`10.5281/zenodo.25780870`), an interactive Hugging Face demo (`https://huggingface.co/spaces/csa7mdm/langextract-core-arafinnews`), and an upstream optimization proposal for `google/langextract` (`PR #751`). Its benchmark harnesses (`benchmarks/bench_vs_langextract.py`, `benchmarks/bench_v040_academic.py`, and `bench_langextract_rigorous.py`) allow researchers to verify both in-process `PyO3` speedup, ablation behavior, and adversarial no-match rejection across Arabic and English workloads.

# AI usage disclosure

AI coding assistants were used during development to assist with test scaffolding, benchmark script generation, and manuscript drafting. All architectural design decisions, `#![forbid(unsafe_code)]` safety reviews, and empirical benchmark executions were performed and verified by the author.

# References
