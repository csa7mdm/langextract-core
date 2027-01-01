import difflib
import json
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path
from rapidfuzz import fuzz

sys.stdout.reconfigure(encoding="utf-8")

BENCH_DIR = Path(r"d:\workspace\Me\_scratch\arafinnews-bench")
CORPUS_FILE = BENCH_DIR / "corpus.txt"
SNIPPETS_FILE = BENCH_DIR / "snippets.json"
LANGEXTRACT_EXE = Path(r"E:\workspace\langextract-core\target\release\langextract-core.exe")
OUT_MD = Path(r"E:\workspace\langextract-core\benchmarks\RAPIDFUZZ_ARAFINNEWS_RESULTS.md")


def build_segments(source: str):
    segments = []
    pos = 0
    for part in re.split(r"([.\n]+)", source):
        if not part:
            continue
        if not re.fullmatch(r"[.\n]+", part) and len(part.strip()) >= 15:
            s = part.strip()
            leading = len(part) - len(part.lstrip())
            segments.append((pos + leading, pos + leading + len(s), s))
        pos += len(part)

    inv = {}
    for idx, (_, _, s) in enumerate(segments):
        for tok in s.split():
            inv.setdefault(tok, []).append(idx)
    return segments, inv


def run_rapidfuzz(segments, inv, queries: list[str], threshold: float = 75.0):
    results = []
    for q in queries:
        cand_counts = {}
        for tok in q.split():
            for si in inv.get(tok, ()):
                cand_counts[si] = cand_counts.get(si, 0) + 1
        top_cands = sorted(cand_counts.items(), key=lambda x: x[1], reverse=True)[:20]
        best = None
        best_r = 0.0
        for si, _ in top_cands:
            st, en, txt = segments[si]
            r = fuzz.ratio(q, txt)
            if r >= threshold and r > best_r:
                best_r = r
                best = (st, en)
        results.append(best)
    return results


def run_difflib(segments, inv, queries: list[str], threshold: float = 0.75):
    results = []
    for q in queries:
        cand_counts = {}
        for tok in q.split():
            for si in inv.get(tok, ()):
                cand_counts[si] = cand_counts.get(si, 0) + 1
        top_cands = sorted(cand_counts.items(), key=lambda x: x[1], reverse=True)[:20]
        best = None
        best_r = 0.0
        for si, _ in top_cands:
            st, en, txt = segments[si]
            r = difflib.SequenceMatcher(None, q, txt).ratio()
            if r >= threshold and r > best_r:
                best_r = r
                best = (st, en)
        results.append(best)
    return results


def main():
    corpus = CORPUS_FILE.read_text(encoding="utf-8")
    queries = json.loads(SNIPPETS_FILE.read_text(encoding="utf-8"))
    segments, inv = build_segments(corpus)

    # 1. langextract-core CLI (3 warmups, 10 timed runs)
    for _ in range(3):
        subprocess.run(
            [str(LANGEXTRACT_EXE), "align", "--input", str(CORPUS_FILE), "--snippets", str(SNIPPETS_FILE), "--fuzzy-threshold", "0.75"],
            capture_output=True, text=True, encoding="utf-8", check=True,
        )
    rust_ms = []
    rust_matches = []
    for _ in range(10):
        t0 = time.perf_counter()
        proc = subprocess.run(
            [str(LANGEXTRACT_EXE), "align", "--input", str(CORPUS_FILE), "--snippets", str(SNIPPETS_FILE), "--fuzzy-threshold", "0.75"],
            capture_output=True, text=True, encoding="utf-8", check=True,
        )
        rust_ms.append((time.perf_counter() - t0) * 1000.0)
        rust_matches = json.loads(proc.stdout)["matches"]
    rust_matched = sum(1 for m in rust_matches if m and m.get("matched"))

    # 2. RapidFuzz C++ in-process (3 warmups, 10 timed runs)
    for _ in range(3):
        run_rapidfuzz(segments, inv, queries)
    rf_ms = []
    rf_matches = []
    for _ in range(10):
        t0 = time.perf_counter()
        rf_matches = run_rapidfuzz(segments, inv, queries)
        rf_ms.append((time.perf_counter() - t0) * 1000.0)
    rf_matched = sum(1 for m in rf_matches if m is not None)

    # 3. Python difflib in-process (3 warmups, 10 timed runs)
    for _ in range(3):
        run_difflib(segments, inv, queries)
    df_ms = []
    df_matches = []
    for _ in range(10):
        t0 = time.perf_counter()
        df_matches = run_difflib(segments, inv, queries)
        df_ms.append((time.perf_counter() - t0) * 1000.0)
    df_matched = sum(1 for m in df_matches if m is not None)

    rust_med = round(statistics.median(rust_ms), 2)
    rf_med = round(statistics.median(rf_ms), 2)
    df_med = round(statistics.median(df_ms), 2)

    report = (
        f"# AraFinNews Head-to-Head: langextract-core vs RapidFuzz vs Python difflib\n\n"
        f"- **Corpus:** 25 real `ArabicNLP-UK/AraFinNews` articles (`{len(corpus):,}` Unicode chars, `{len(corpus.encode('utf-8')):,}` UTF-8 bytes)\n"
        f"- **Queries:** `{len(queries)}` real Arabic financial clauses with simulated LLM orthographic normalization\n"
        f"- **`langextract-core.exe` CLI (incl. OS process spawn):** `{rust_med} ms` median | Matched: `{rust_matched}/{len(queries)}`\n"
        f"- **`RapidFuzz` C++ indexed baseline (in-process, no Arabic normalizer):** `{rf_med} ms` median | Matched: `{rf_matched}/{len(queries)}`\n"
        f"- **Python `difflib` indexed baseline (in-process):** `{df_med} ms` median | Matched: `{df_matched}/{len(queries)}`\n\n"
        f"> **Honest Engineering Note:** `RapidFuzz` runs in-process in C++ without process spawn overhead, whereas `langextract-core.exe` includes Windows process spawn + JSON I/O overhead while adding built-in Arabic orthographic folding (`أ/إ/آ->ا`, `ة->ه`, `ى->ي`, tashkeel stripping) and `used_spans` deduplication.\n"
    )
    OUT_MD.write_text(report, encoding="utf-8")
    print(json.dumps({
        "rust_cli_median_ms": rust_med,
        "rust_matched": rust_matched,
        "rapidfuzz_inprocess_median_ms": rf_med,
        "rapidfuzz_matched": rf_matched,
        "difflib_inprocess_median_ms": df_med,
        "difflib_matched": df_matched,
    }, indent=2))


if __name__ == "__main__":
    main()
