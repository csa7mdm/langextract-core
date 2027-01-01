import difflib
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path
import langextract_core
from rapidfuzz import fuzz

sys.stdout.reconfigure(encoding="utf-8")

BENCH_DIR = Path(r"d:\workspace\Me\_scratch\arafinnews-bench")
CORPUS_FILE = BENCH_DIR / "corpus.txt"
SNIPPETS_FILE = BENCH_DIR / "snippets.json"
OUT_JSON = Path(r"E:\workspace\langextract-core\benchmarks\v040_results.json")
OUT_MD = Path(r"E:\workspace\langextract-core\benchmarks\V040_ACADEMIC_BENCHMARKS.md")


def fetch_hf_rows(dataset: str, config: str, split: str, length: int = 100):
    url = (
        f"https://datasets-server.huggingface.co/rows"
        f"?dataset={dataset}&config={config}&split={split}&offset=0&length={length}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "langextract-core-bench/0.4.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return [r["row"] for r in data.get("rows", [])]


def bench_arafinnews_inprocess():
    corpus = CORPUS_FILE.read_text(encoding="utf-8")
    queries = json.loads(SNIPPETS_FILE.read_text(encoding="utf-8"))

    # Warmup
    for _ in range(5):
        langextract_core.align_snippets(corpus, queries, fuzzy_threshold=0.75)

    pyo3_ms = []
    hits = []
    for _ in range(25):
        t0 = time.perf_counter()
        hits = langextract_core.align_snippets(corpus, queries, fuzzy_threshold=0.75)
        pyo3_ms.append((time.perf_counter() - t0) * 1000.0)

    matched = sum(1 for m in hits if m.get("matched"))
    methods = {}
    for m in hits:
        k = m.get("method") or "unmatched"
        methods[k] = methods.get(k, 0) + 1

    # Ablation: exact-only (threshold=1.0) vs fuzzy+arabic-norm (threshold=0.75)
    exact_hits = langextract_core.align_snippets(corpus, queries, fuzzy_threshold=1.0)
    exact_matched = sum(1 for m in exact_hits if m.get("matched"))

    # Ablation: repeated-mention deduplication (3 copies of a clause)
    rep_doc = "أرباح الشركة ارتفعت 12%.\nفقرة أخرى.\nأرباح الشركة ارتفعت 12%."
    rep_hits = langextract_core.align_snippets(
        rep_doc, ["أرباح الشركة ارتفعت 12%", "أرباح الشركة ارتفعت 12%"], fuzzy_threshold=0.75
    )
    distinct_spans = len({(h["start_char"], h["end_char"]) for h in rep_hits if h.get("matched")})

    return {
        "corpus_chars": len(corpus),
        "queries": len(queries),
        "pyo3_median_ms": round(statistics.median(pyo3_ms), 3),
        "pyo3_p95_ms": round(sorted(pyo3_ms)[int(0.95 * (len(pyo3_ms) - 1))], 3),
        "pyo3_min_ms": round(min(pyo3_ms), 3),
        "pyo3_matched": matched,
        "methods": methods,
        "ablation_exact_only_matched": exact_matched,
        "ablation_fuzzy_norm_matched": matched,
        "ablation_repeated_mentions_distinct_spans": distinct_spans,
    }


def bench_qa_dataset(name: str, dataset: str, config: str, split: str, limit: int = 80):
    try:
        rows = fetch_hf_rows(dataset, config, split, length=limit)
    except Exception:
        from datasets import load_dataset
        ds = load_dataset(dataset, config, split=split)
        rows = [ds[i] for i in range(min(limit, len(ds)))]
    pairs = []
    for r in rows:
        ctx = r.get("context") or ""
        ans_list = (r.get("answers") or {}).get("text") or []
        if ctx and ans_list and len(ans_list[0].strip()) >= 3:
            pairs.append((ctx, ans_list[0].strip()))

    rust_ms, rf_ms, df_ms = [], [], []
    rust_ok, rf_ok, df_ok = 0, 0, 0

    for ctx, ans in pairs:
        t0 = time.perf_counter()
        res = langextract_core.align_snippets(ctx, [ans], fuzzy_threshold=0.75)
        rust_ms.append((time.perf_counter() - t0) * 1000.0)
        if res and res[0].get("matched"):
            rust_ok += 1

        t1 = time.perf_counter()
        r_score = fuzz.partial_ratio(ans, ctx)
        rf_ms.append((time.perf_counter() - t1) * 1000.0)
        if r_score >= 75.0:
            rf_ok += 1

        t2 = time.perf_counter()
        # Line-level difflib scan
        best = 0.0
        for line in ctx.splitlines():
            best = max(best, difflib.SequenceMatcher(None, ans, line).ratio())
        df_ms.append((time.perf_counter() - t2) * 1000.0)
        if best >= 0.75 or ans in ctx:
            df_ok += 1

    return {
        "name": name,
        "samples": len(pairs),
        "rust_matched": rust_ok,
        "rust_median_ms": round(statistics.median(rust_ms), 4) if rust_ms else None,
        "rapidfuzz_matched": rf_ok,
        "rapidfuzz_median_ms": round(statistics.median(rf_ms), 4) if rf_ms else None,
        "difflib_matched": df_ok,
        "difflib_median_ms": round(statistics.median(df_ms), 4) if df_ms else None,
    }


def main():
    results = {"version": "0.4.0", "arafinnews": bench_arafinnews_inprocess(), "qa_datasets": []}
    for name, ds, cfg, sp in [
        ("ARCD (Arabic)", "hsseinmz/arcd", "plain_text", "validation"),
        ("XQuAD (Arabic)", "google/xquad", "xquad.ar", "validation"),
        ("XQuAD (English)", "google/xquad", "xquad.en", "validation"),
    ]:
        try:
            results["qa_datasets"].append(bench_qa_dataset(name, ds, cfg, sp, limit=80))
        except Exception as exc:
            results["qa_datasets"].append({"name": name, "error": str(exc)})

    OUT_JSON.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    af = results["arafinnews"]
    lines = [
        "# langextract-core v0.4.0 Academic & Multilingual Benchmarks",
        "",
        "## 1. AraFinNews In-Process PyO3 & Ablation (25 Arabic Financial Clauses)",
        f"- **Corpus:** `{af['corpus_chars']}` Unicode chars, `{af['queries']}` queries",
        f"- **In-Process PyO3 (`langextract_core.align_snippets`):** `{af['pyo3_median_ms']} ms` median (`{af['pyo3_p95_ms']} ms` p95, `{af['pyo3_min_ms']} ms` min) | Matched: `{af['pyo3_matched']}/{af['queries']}`",
        f"- **Method Breakdown:** `{json.dumps(af['methods'])}`",
        f"- **Ablation — Exact-Only (`threshold=1.0`, still with Arabic norm):** `{af['ablation_exact_only_matched']}/{af['queries']}`",
        f"- **Ablation — Full Engine (`threshold=0.75` + Arabic norm + Ukkonen):** `{af['ablation_fuzzy_norm_matched']}/{af['queries']}`",
        f"- **Ablation — Repeated-Mention `used_spans` Distinct Spans:** `{af['ablation_repeated_mentions_distinct_spans']}/2`",
        "",
        "## 2. ARCD & XQuAD Cross-Lingual Grounding Evaluation",
        "| Dataset | Samples | langextract-core (PyO3) | Median ms | RapidFuzz | Median ms | difflib | Median ms |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for q in results["qa_datasets"]:
        if "error" in q:
            lines.append(f"| {q['name']} | ERROR | {q['error']} | - | - | - | - | - |")
        else:
            lines.append(
                f"| {q['name']} | {q['samples']} | {q['rust_matched']}/{q['samples']} | {q['rust_median_ms']} | "
                f"{q['rapidfuzz_matched']}/{q['samples']} | {q['rapidfuzz_median_ms']} | "
                f"{q['difflib_matched']}/{q['samples']} | {q['difflib_median_ms']} |"
            )
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
