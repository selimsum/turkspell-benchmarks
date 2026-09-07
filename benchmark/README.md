# Turkspell Benchmark v1 (Unified Flagship)

An independent, reproducible, next-generation benchmark suite for Turkish spell checking engines and Hunspell dictionaries.

Turkspell Benchmark v1 merges **Empirical V4** (6-axis empirical & mined errors, 10,000 words) and **Official Gold V4** (deep agglutinative morphology & dual-standard TDK/Dil Derneği tests) into a single unified benchmark containing **over 12,300 test words**.

---

## Dataset Overview

The unified dataset is maintained under `data/active/v1/`:

- **`bench_v1_clean.csv`** (5,187 rows): Clean authority control words across frequency tiers and agglutinative chains.
- **`bench_v1_misspelled_tdk.csv`** (7,198 rows): Complete misspelled test set evaluated against strict TDK orthography and circumflex rules.
- **`bench_v1_misspelled_dd.csv`** (7,054 rows): Misspelled test set evaluated against Dil Derneği conventions.
- **`bench_v1_clean_dd_variants.csv`** (144 rows): Circumflex words accepted as clean under Dil Derneği conventions.
- **`manifest.json`**: Deterministic SHA-256 hashes, slice distributions, and row counts.

### Slices Breakdown (TDK Standard)

| Slice | Share | Count | Description / Source | Examples |
|---|:---:|:---:|---|---|
| **`empirical_real`** | 21.2% | 1,527 | Observed real-world typos paired with verified gold targets from Turkish web corpora and Wikipedia errors | *yanlız → yalnız, orjinal → orijinal, herşey → her şey* |
| **`keyboard_levenshtein`** | 24.4% | 1,754 | Realistic Damerau-Levenshtein edits: adjacent-key substitutions (QWERTY & F-Klavye), omissions, insertions, and transpositions | *kitap → kitao, arkadaş → arkdaş, kalem → kaleem* |
| **`diacritic_ascii`** | 19.0% | 1,370 | Partial and full ASCII-typing folds on Turkish diacritics (ş, ğ, ç, ö, ü, ı, â, î, û) | *çalışma → calisma, ağaç → agaç, gözlük → gozluk* |
| **`phonetic_speech`** | 10.7% | 773 | Metathesis (ln↔nl, rp↔pr), silent-ğ drops, and spoken colloquial elisions (-acağım → -ıcam, -ıyor → -ıyo) | *kiprik → kirpik, yapıcam → yapacağım, geliyo → geliyor* |
| **`morphophonological`** | 10.2% | 736 | Turkish vowel harmony violations, consonant softening/hardening failures, and vowel elision omissions | *evlar → evler, ağaçı → ağacı, şehire → şehre* |
| **`deep_affix`** | 7.5% | 541 | Deeply agglutinated affixation chains testing multi-suffix morphological stress limits | *öğretmenlerimizinkinden, tezgâhtarlarımızca* |
| **`orthography_circumflex`** | 6.9% | 497 | Strict circumflex shifts (enriched by Gold V4 pairs) and enclitic/particle spacing errors (de/da, ki, mi) | *rüzgar → rüzgâr, dâhil → dahil, birtakım → bir takım* |

### Clean Control Set (5,187 Words)

- Stratified across frequency tiers (Very High, High, Medium, Low).
- Includes nominal/verbal base stems and productive agglutinative inflections (plural, possessive, case suffixes with 4-way vowel harmony).
- 100% validated against reference lexicons via streaming `hunspell -l`, guaranteeing 0 false alarms on standard Turkish.

---

## Compiling the Dataset

To regenerate or verify the unified dataset deterministically:

```bash
# Compile Turkspell Benchmark v1 from active source datasets
python tools/build_turkspell_v1.py
```

---

## Running Benchmarks

### 1. Unified Runner (Recommended)
```bash
# Run V4 suite interactively or directly
python run.py --suite v4

# Fast smoke test (e.g. 100 words)
python run.py --suite v4 --limit 100

# Full comparison across all competitor dictionaries
python run.py --suite v4 --dict all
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
