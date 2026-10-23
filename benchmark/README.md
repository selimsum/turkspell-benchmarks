# Turkspell Benchmark v2 (Flagship)

An independent, reproducible, next-generation benchmark suite for Turkish spell checking engines and Hunspell dictionaries.

---

## Dataset Overview

The flagship dataset is maintained under `data/active/v2/`:

- **`bench_v2_clean.csv`** (10,000 rows): Universal clean control words verified across both TDK and Dil Derneği profiles.
- **`bench_v2_clean_dd_variants.csv`** (723 rows): Additional clean words and unhatted variants accepted under Dil Derneği conventions.
- **`bench_v2_misspelled_tdk.csv`** (13,639 rows): Complete misspelled test set evaluated against strict TDK orthography and circumflex rules.
- **`bench_v2_misspelled_dd.csv`** (14,952 rows): Misspelled test set evaluated against Dil Derneği conventions.
- **`manifest.json`**: Deterministic SHA-256 hashes, slice distributions, and row counts.

### Slices Breakdown (TDK & DD Standards)

| Slice | TDK Count | DD Count | Description / Source | Examples |
|---|:---:|:---:|---|---|
| **`empirical_real`** | 3,468 | 3,496 | Observed real-world typos paired with verified gold targets from Turkish web corpora and Wikipedia errors | *yanlız → yalnız, orjinal → orijinal, traş → tıraş* |
| **`keyboard_levenshtein`** | 2,632 | 2,988 | Realistic Damerau-Levenshtein edits: adjacent-key substitutions (QWERTY & F-Klavye), omissions, insertions, and transpositions | *kitap → kitao, arkadaş → arkdaş, kalem → kaleem* |
| **`diacritic_ascii`** | 2,197 | 2,492 | Partial and full ASCII-typing folds on Turkish diacritics (ş, ğ, ç, ö, ü, ı, â, î, û) | *çalışma → calisma, ağaç → agaç, gözlük → gozluk* |
| **`morphophonological`** | 1,710 | 1,986 | Turkish vowel harmony violations, consonant softening/hardening failures, and vowel elision omissions | *evlar → evler, ağaçı → ağacı, şehire → şehre* |
| **`phonetic_speech`** | 1,652 | 1,995 | Metathesis (ln↔nl, rp↔pr), silent-ğ drops, and spoken colloquial elisions (-acağım → -ıcam, -ıyor → -ıyo) | *kiprik → kirpik, yapıcam → yapacağım, geliyo → geliyor* |
| **`orthography_circumflex`** | 993 | 996 | Strict circumflex shifts and canonical single-word orthographic errors | *rüzgar → rüzgâr, kağıt → kâğıt, mahkum → mahkûm* |
| **`deep_affix`** | 987 | 999 | Deeply agglutinated affixation chains testing multi-suffix morphological stress limits | *öğretmenlerimizinkinden, tezgâhtarlarımızca* |

---

## Compiling the Dataset

To regenerate or verify the unified dataset deterministically:

```bash
# Compile Turkspell Benchmark v2 from active source datasets
python tools/build_turkspell_v2.py
```

---

## Running Benchmarks

### 1. Unified Runner (Recommended)
```bash
# Run V2 suite interactively or directly
python run.py --suite v2

# Fast slice-balanced smoke test (e.g. 100 words)
python run.py --suite v2 --limit 100

# Full comparison across all competitor dictionaries
python run.py --suite v2 --dict all
```

### 2. Fast Streaming Benchmark
```bash
# Run streaming evaluation across all available dictionaries
python benchmark/run_benchmark.py

# Run on Turkspell flagship only
python benchmark/run_benchmark.py --only turkspell
```

### 3. Turkspell Diagnostic & Failure Inspector
```bash
# Run Turkspell-only diagnostic and produce human-readable failure report
python benchmark/run_turkspell_only.py
```
