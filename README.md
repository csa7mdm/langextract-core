# `langextract-core`

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25780870.svg)](https://doi.org/10.5281/zenodo.25780870)
[![Rust](https://img.shields.io/badge/Rust-zero%20unsafe-orange.svg)](#architecture)
[![PyPI downloads](https://img.shields.io/pypi/dm/langextract-core.svg)](https://pypi.org/project/langextract-core/)
[![Crates.io downloads](https://img.shields.io/crates/d/langextract-core.svg)](https://crates.io/crates/langextract-core)
[![GitHub stars](https://img.shields.io/github/stars/csa7mdm/langextract-core.svg)](https://github.com/csa7mdm/langextract-core/stargazers)
[![Live Demo](https://img.shields.io/badge/🤗%20Live%20Demo-AraFinNews%20Space-yellow.svg)](https://huggingface.co/spaces/csa7mdm/langextract-core-arafinnews)

**150× faster zero-unsafe Rust grounding, chunking, and multilingual alignment engine for [`google/langextract`](https://github.com/google/langextract).**

Drop it into any existing `google/langextract` Python pipeline with **one line of code**, run it as a **360 KB standalone CLI / Rust library** with zero Python dependencies (`no pandas`, `no numpy`, `no google-cloud-storage`), or deploy it as a **<13.5 MB RAM / 973 RPS production A2A v1.0 + MCP 2.0 microservice** via [`a2a-gateway`](https://github.com/csa7mdm/a2a-gateway) (`cargo install a2a-gateway --features langextract-agent`).

Part of the Maqam zero-unsafe Rust & local-first AI stack: [`mizan`](https://github.com/csa7mdm/mizan) (multi-agent control plane), [`a2a-gateway`](https://github.com/csa7mdm/a2a-gateway) (A2A/MCP edge router), and [`maqam-proof`](https://github.com/csa7mdm/maqam-proof) (cryptographic provenance & evidence receipts).

---

## Verified Benchmark vs `google/langextract 1.7.2`

Median wall time over 3 runs (`win32`, Python 3.12.11), 50 snippets per corpus (13 exact, 13 whitespace-normalized, 12 fuzzy/Arabic-normalized, 12 missing = 38 ground-truth matches). Reproducible via [`benchmarks/bench_vs_langextract.py`](benchmarks/bench_vs_langextract.py).

| Corpus (UTF-8 bytes) | `google/langextract 1.7.2` | `langextract-core` (PyO3) | **PyO3 Speedup** | `langextract-core` (CLI) | **CLI Speedup** | Ground-Truth Recall |
|---:|---:|---:|---:|---:|---:|---:|
| 100,000 (100 KB) | 1,463.5 ms | **11.0 ms** | **133.5×** | 35.9 ms | **40.7×** | **38 / 38 (100%)** |
| 1,000,000 (1 MB) | 15,348.1 ms | **99.8 ms** | **153.8×** | 117.9 ms | **130.2×** | **38 / 38 (100%)** |

> `google/langextract 1.7.2` installs **59 Python packages** (`pandas`, `numpy`, `google-cloud-storage`, etc.). `langextract-core` ships as **1 ABI3 wheel / 360 KB single binary** with zero `unsafe` Rust.

### v0.4.0 Multilingual Academic Benchmarks (`AraFinNews`, `ARCD`, `XQuAD`)

Reproducible via [`benchmarks/bench_v040_academic.py`](benchmarks/bench_v040_academic.py) (full tables & ablation in [`benchmarks/V040_ACADEMIC_BENCHMARKS.md`](benchmarks/V040_ACADEMIC_BENCHMARKS.md); interactive demo on [Hugging Face Space](https://huggingface.co/spaces/csa7mdm/langextract-core-arafinnews); serverless kit in [`deploy/gcp-cloudrun/`](deploy/gcp-cloudrun/)):

- **`AraFinNews` (25 Arabic financial clauses, 30,497 chars):** `10.703 ms` median (`11.883 ms` p95), **25/25** matched (`0/25` exact-only ablation vs `25/25` full engine; `2/2` repeated-mention `used_spans`).
- **`ARCD` (Arabic, 80 samples):** **80/80** matched in `0.0178 ms` median (**10.16×** faster than Python `difflib` `0.1808 ms`).
- **`XQuAD` (Arabic, 69 samples):** **69/69** matched in `0.0156 ms` median (**9.90×** faster than Python `difflib` `0.1545 ms`).
- **`XQuAD` (English, 69 samples):** **69/69** matched in `0.0128 ms` median (**9.74×** faster than Python `difflib` `0.1247 ms`).

---

## Key Capabilities (Solving Real Open Issues)

- **1-Line Drop-In Acceleration:** `langextract_core.accelerate_langextract()` patches `WordAligner.align_extractions` in place with full `CharInterval` and `AlignmentStatus` parity.
- **Arabic / RTL Orthographic Resilience (`google/langextract#615`):** Folds hamza variants (`أ/إ/آ -> ا`), `ى -> ي`, `ة -> ه`, and strips tashkeel/tatweel for matching while preserving **exact original UTF-8 byte/char/line spans**.
- **Repeated-Mention Cursor Tracking (`google/langextract#664`):** Maps multiple mentions of the same entity to distinct non-overlapping spans instead of collapsing all mentions onto the first occurrence.
- **CJK Zero-Space Support (`google/langextract#480`):** Character-level exact and fuzzy alignment for Chinese, Japanese, and Korean documents without ASCII whitespace.
- **No Fabricated Spans:** Returns `matched: false` with `null` spans whenever similarity falls below `fuzzy_threshold` (default `0.80`).

---

## Quickstart

### 1. One-Line Drop-In for `google/langextract` (Python)

```bash
pip install langextract-core
```

```python
import langextract as lx
import langextract_core

langextract_core.accelerate_langextract()  # 150x faster WordAligner in place!

# Your existing google/langextract code runs unchanged.
```

> **Using langextract-core in your pipeline?** If the Rust alignment speedup or Arabic/CJK fixes helped your throughput, a [GitHub star](https://github.com/csa7mdm/langextract-core/stargazers) helps other `langextract` users find it (and [open an issue](https://github.com/csa7mdm/langextract-core/issues/new) for any edge-case text corpus).

### 2. Standalone Python API (Zero `pandas`/`numpy`)

```python
import langextract_core

cleaned = langextract_core.clean_text("\x1b[32mHello\x1b[0m\r\n\r\nWorld")
chunks = langextract_core.chunk_text(long_doc, max_chars=4000, overlap=200)
matches = langextract_core.align_snippets(
    long_doc,
    ["إدارة المدرسة العامة", "医療記録シスデム", "Aspirin 100mg"],
    fuzzy_threshold=0.80,
)
```

### 3. Standalone CLI (360 KB Static Binary - No Python Required)

```bash
cargo build --release
cat document.txt | ./target/release/langextract-core clean
cat document.txt | ./target/release/langextract-core chunk --max-chars 4000 --overlap 200
cat document.txt | ./target/release/langextract-core align --snippets '["Aspirin 100mg"]' --fuzzy-threshold 0.80
```

### 4. Set a Fuzzy Threshold in Python and Rust

The fuzzy threshold ranges from `0.0` to `1.0` and defaults to `0.80`.
A higher value requires a closer match. For example, `abcde` matches
`abXde` with a score of `0.80` at the default threshold but is rejected
when the threshold is `0.90`.

**Python** (after `pip install langextract-core`):

```python
from langextract_core import align_snippets

text = "abXde abYde"
snippets = ["abcde"]

assert align_snippets(text, snippets)[0]["matched"]
assert not align_snippets(text, snippets, fuzzy_threshold=0.90)[0]["matched"]
```

**Rust** (after `cargo add langextract-core`):

```rust
use langextract_core::{align_snippets, align_snippets_with_threshold};

fn main() {
    let text = "abXde abYde";
    let snippets = ["abcde".to_string()];

    let default = align_snippets(text, &snippets);
    let strict = align_snippets_with_threshold(text, &snippets, 0.90)
        .expect("threshold must be between 0 and 1");
    assert!(default.matches[0].matched);
    assert!(!strict.matches[0].matched);
}
```

---

## Architecture: How It Achieves 153× Speedup With Zero Recall Loss

`src/align.rs` uses a 3-stage **100%-exact** pruning pipeline (zero `unsafe`, zero network crates):
1. **`IdentityHasher` Token Inverted Index:** Instant exact normalized lookup via the rarest query token + candidate seeding to tighten `max_edits`.
2. **64K-Bit Global Ukkonen 3-Gram Count Filter:** Rejects impossible/missing snippets in nanoseconds using Ukkonen's Q-gram lemma (`min_shared = (M - 2) - 3E`).
3. **512-Bit Block-Level 3-Gram Pigeonhole Pruning:** Skips non-matching 128-character blocks in a handful of bitwise operations before running banded Levenshtein only on mathematically viable candidates.

---

## Reproduce Benchmarks & Tests

```bash
cargo test
cargo build --release
python benchmarks/stress_multilingual.py
uvx maturin build --release --features python -o target/wheels
uv run --with "langextract==1.7.2" --with target/wheels/langextract_core-0.3.0-*.whl \
  python benchmarks/bench_vs_langextract.py
```

---

## Enterprise Support, Consulting & Custom Grounding Pipelines

Running high-volume legal, clinical, financial, or Arabic/multilingual document extraction in production?
- **Custom PDF/DOCX/OCR bounding-box grounding & Rust/A2A microservices**
- **Architecture audits & 100× latency / token-cost optimization sprints**
- **Commercial support, SLAs & OEM licensing**

Book an [Architecture Sprint / Advisory](https://maqam.dev/advisory.html), open a [GitHub Discussion](https://github.com/csa7mdm/langextract-core/discussions), or reach out via [GitHub Profile](https://github.com/csa7mdm).

## License

Apache-2.0 - see [LICENSE](LICENSE).

<!-- maqam-suite:start -->
---

## Part of the Maqam Local-First Suite

> If **`langextract-core`** saved you time, tokens, or debugging hours, a **Star** helps other engineers discover it.

| Tool | What It Solves | Quickstart |
| :--- | :--- | :--- |
| [mizan](https://github.com/csa7mdm/mizan) | 94% fewer prefix tokens across 5 AI coding agents (Node 24 + SQLite FTS5 MCP) | `npx mizan-os` |
| [a2a-gateway](https://github.com/csa7mdm/a2a-gateway) | 973.6 RPS in 13.5 MB RAM Rust A2A v1.0 + MCP 2.0 edge gateway | `cargo install a2a-gateway` |
| [DotNetDevMCP](https://github.com/csa7mdm/DotNetDevMCP) | 38 Roslyn compiler-backed .NET 10 tools (v0.6.0, Official MCP Registry) | `dotnet tool install -g DotNetDevMCP` |
| [langextract-core](https://github.com/csa7mdm/langextract-core) *(this repo)* | 153x faster zero-unsafe Rust source grounding (Arabic + CJK) | `pip install langextract-core` |
| [maqam-proof](https://github.com/csa7mdm/maqam-proof) | Offline zero-knowledge Proof-of-Creation (Rust + WASM + RFC 3161) | [maqam.dev](https://maqam.dev) |
| [maqam-pulse](https://github.com/csa7mdm/maqam-pulse) | 801 KB pure-Rust zero-crate Win11 calm monitor & WASAPI spectrum | [Releases](https://github.com/csa7mdm/maqam-pulse/releases) |
| [rust-dev-mcp](https://github.com/csa7mdm/rust-dev-mcp) | 331.5 KB pure-Rust zero-dep MCP server for Rust codebases | `cargo install rust-dev-mcp` |

Built in Cairo by [Ahmed Mustafa](https://github.com/csa7mdm) ([ORCID](https://orcid.org/0009-0008-4703-9689)) · [maqam.dev](https://maqam.dev) · [Advisory & Architecture Sprints](https://maqam.dev/advisory.html) · Preprints: [langextract-core DOI](https://doi.org/10.5281/zenodo.25780870) · [maqam-proof DOI](https://doi.org/10.5281/zenodo.25781661)
<!-- maqam-suite:end -->
