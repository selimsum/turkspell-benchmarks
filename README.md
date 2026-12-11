# Turkspell Benchmarks

[![Benchmark Smoke](https://github.com/selimsum/turkspell-benchmarks/actions/workflows/benchmark-smoke.yml/badge.svg)](https://github.com/selimsum/turkspell-benchmarks/actions/workflows/benchmark-smoke.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)
![Zero Runtime Deps](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen.svg)
![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)

A standalone, reproducible, multi-dimensional benchmark suite for evaluating and comparing Turkish Hunspell dictionaries and spell-checking engines across **Windows, macOS, and Linux**.

Turkspell Benchmarks provides standardized error-detection evaluations, suggestion-ranking benchmarks, affix overgeneration security traps, deep agglutination stress tests, proper-noun and abbreviation rulesets, and multi-domain corpus coverage analysis across dual institutional standards (**TDK** and **Dil Derneği**).

---

## Prerequisites & Setup

### 1. System Requirements
- **Python 3.9+** (uses **zero third-party Python runtime dependencies** — standard library only)
- **Hunspell CLI** (`hunspell`) installed on your `PATH` (or pointed to via `HUNSPELL_BIN`):
  - **Linux (Debian / Ubuntu):** `sudo apt-get update && sudo apt-get install -y hunspell`
  - **Linux (Fedora):** `sudo dnf install -y hunspell`
  - **macOS (Homebrew):** `brew install hunspell`
  - **Windows (WinGet / Scoop / MSYS2):** `winget install -e --id ezwinports.hunspell` *(Note: on Windows 10/11, the built-in `Windows Spell API (tr-TR)` engine also runs natively via `--dict winspell` with no external binary required)*

### 2. Clone & Optional Install
```bash
git clone https://github.com/selimsum/turkspell-benchmarks.git
cd turkspell-benchmarks
```

You can run directly with `python run.py` without installing anything. Optionally, install in editable mode with `pytest` for development:
```bash
pip install -e ".[dev]"
```

### 3. Target Dictionaries (Custom, Baselines, or Turkspell)
You can benchmark any local Hunspell dictionary immediately by passing `--dict /path/to/tr.dic` (or on Windows 10/11, `--dict winspell`).

Third-party competitor dictionary binaries are **not** bundled in git (see [Third-Party Dictionaries & Upstream Licenses](#third-party-dictionaries--upstream-licenses)). Download them on demand into the gitignored `external_dictionaries/` directory with [`tools/fetch_dictionaries.py`](tools/fetch_dictionaries.py):
```bash
# Download all third-party baselines (or pass e.g. `tdd-ai` for a single one)
python tools/fetch_dictionaries.py
```

If you also want to benchmark **Turkspell** profiles (`Universal`, `TDK`, `DD`), clone the [selimsum/turkspell](https://github.com/selimsum/turkspell) repository alongside this folder (or point `TURKSPELL_REPO` / `--turkspell-repo` to it):
```bash
git clone https://github.com/selimsum/turkspell.git ../turkspell
```

---

## Quick Start

### Run with Baselines or a Custom Dictionary
```bash
# Benchmark your own custom Hunspell dictionary (.dic file or directory)
python run.py --suite v3 --dict /path/to/your/tr.dic

# Fetch competitor baselines and run a fast 50-row smoke test
python tools/fetch_dictionaries.py tdd-ai
python run.py --suite v3 --dict tdd-ai --limit 50 --non-interactive

# Benchmark all downloaded competitor baselines
python run.py --suite v3 --dict competitors --limit 50 --non-interactive
```

### Interactive Mode
Simply run `python run.py` to interactively pick a benchmark suite, target dictionaries (or enter a custom `.dic`/folder path), and run options:
```bash
python run.py
```

### Direct CLI Options
```bash
# Run flagship Turkspell Benchmark v3 (TURK-FIDELITY: 100k tokens + 1.5k overgeneration traps)
python run.py --suite v3

# Run specific suites (v3, v2, mukayese, circumflex, proper_nouns, abbreviations, gold, deep_affix, corpus, all)
python run.py --suite proper_nouns
python run.py --suite abbreviations
python run.py --suite circumflex
python run.py --suite mukayese
python run.py --suite gold
python run.py --suite deep_affix
python run.py --suite corpus --corpus wiki

# Evaluate all three Turkspell profiles (Universal, TDK, DD)
python run.py --suite v3 --dict turkspell_all --turkspell-repo /path/to/turkspell

# Compare Turkspell alongside Windows Spell API (Windows 10/11 only)
python run.py --suite v3 --dict turkspell,winspell

# Run full leaderboard across every available engine and output GitHub-flavored Markdown
python run.py --suite all --dict all --format markdown --non-interactive
```

Available CLI flags:
- `--suite`, `-s`: `v3` (default non-interactive), `v2`, `mukayese`, `circumflex`, `proper_nouns`, `abbreviations`, `gold`, `deep_affix`, `corpus`, or `all`
- `--dict`, `-d`: `turkspell`, `turkspell_all`, `competitors`, `all`, `winspell`, a `.dic` file/prefix/folder path, substring match, or comma-separated list (e.g. `tdd-ai,vdemir`)
- `--turkspell-repo`: Override path to local `turkspell` repository (alternative to `TURKSPELL_REPO` env var)
- `--limit`, `-n`: Cap rows per subset for fast slice-balanced smoke tests
- `--sample-size`: Misspelled words sampled for suggestion ranking (default: `1000`)
- `--seed`: Random seed for suggestion sampling (default: `42`)
- `--corpus`: Target corpus for `--suite corpus` (`wiki` [bundled], `news` [local], `magazine` [local], or `all`)
- `--format`: Console output format (`table`, `markdown`, or `json`)
- `--no-report`: Skip writing individual drop logs to `results/drops/`
- `--non-interactive`: Never prompt on stdin

---

## Architecture and Directory Layout

```text
turkspell-benchmarks/
├── run.py                             # Unified CLI entrypoint (interactive or flags)
├── pyproject.toml                     # Package metadata & pytest configuration
├── LICENSE                            # MIT License
├── .github/workflows/                 # Standalone CI smoke & test workflow
│
├── benchmark/                         # Core benchmark package (zero runtime deps)
│   ├── config.py                      # Cross-platform Hunspell discovery & dataset registry
│   ├── cli.py                         # Argument parsing & interactive prompts
│   ├── runner.py                      # Streaming detection (-l) & parallel suggestion (-a)
│   ├── win_spell.py                   # Optional Windows COM ISpellChecker adapter (tr-TR)
│   ├── metrics.py                     # Precision, Recall, F1, Top-1/3/5, MRR, KS%, overgeneration
│   ├── reporter.py                    # Console tables, Markdown, JSON, and drops logger
│   ├── mutations.py                   # 6-axis deterministic Turkish typo mutators
│   ├── inflections.py                 # Turkish morphological noun/verb inflector
│   ├── lexicons.py                    # Turkish-aware authority wordlist loader
│   ├── collision_filter.py            # Multi-dictionary real-word collision filter
│   ├── mine_empirical_pairs.py        # Verified empirical real-world typo pairs
│   ├── suites/                        # Modular benchmark suite implementations
│   │   ├── base.py                    # Round-robin slice-balanced CSV loader
│   │   ├── turkspell_v3.py            # Turkspell Benchmark v3 (TURK-FIDELITY Flagship)
│   │   ├── turkspell_v2.py            # Turkspell Benchmark v2 (Legacy Flagship)
│   │   ├── deep_affix.py              # Deep Affixation & Agglutination stress test
│   │   ├── gold_v4.py                 # Official Turkspell Gold V4 (TDK-only & TDK+DD)
│   │   ├── mukayese.py                # Mukayese Academic V1 & V2 (Original & Clean)
│   │   ├── circumflex.py              # Circumflex (Şapka) TDK vs Dil Derneği standard
│   │   ├── proper_nouns.py            # Proper Nouns & Apostrophe inflection (NER-based)
│   │   ├── abbreviations.py           # Abbreviations & Sentence boundaries (trseg-41)
│   │   └── corpus_coverage.py         # Multi-domain corpus coverage & speed (Wikipedia + optional local corpora)
│   └── test_*.py                      # Comprehensive unit & dataset contract test suite
│
├── data/                              # Canonical benchmark datasets & corpora
│   ├── active/
│   │   ├── v3/                        # Turkspell Benchmark v3 (TURK-FIDELITY)
│   │   │   ├── bench_v3_clean.csv             # 50,000 zero-leakage clean controls
│   │   │   ├── bench_v3_clean_dd_variants.csv # 1,000 Dil Derneği clean variants
│   │   │   ├── bench_v3_misspelled_tdk.csv    # 50,000 TDK misspelled pairs (8 slices)
│   │   │   ├── bench_v3_misspelled_dd.csv     # 50,000 DD misspelled pairs (8 slices)
│   │   │   ├── bench_v3_overgeneration.csv    # 1,500 affix overgeneration pseudo-words
│   │   │   └── manifest.json                  # Deterministic SHA-256 checksums & slice counts
│   │   ├── v2/                        # Turkspell Benchmark v2
│   │   │   ├── bench_v2_clean.csv             # 10,000 universal clean controls
│   │   │   ├── bench_v2_clean_dd_variants.csv # 723 Dil Derneği clean variants
│   │   │   ├── bench_v2_misspelled_tdk.csv    # 13,639 TDK misspelled pairs
│   │   │   ├── bench_v2_misspelled_dd.csv     # 14,952 DD misspelled pairs
│   │   │   └── manifest.json                  # Deterministic SHA-256 checksums & slice counts
│   │   ├── gold_v4_tdk_only.csv       # TDK-only synthetic benchmark (2,091 rows)
│   │   ├── gold_v4_tdk_dd.csv         # TDK + DD dual-standard benchmark (2,159 rows)
│   │   ├── mukayese_v1_clean.csv      # Curated Mukayese V1 (9,419 rows)
│   │   ├── mukayese_v1_original.csv   # Original Mukayese V1 (10,000 rows)
│   │   ├── mukayese_v2_clean.csv      # Curated Mukayese V2 (7,655 rows)
│   │   ├── mukayese_v2_original.csv   # Original Mukayese V2 (10,000 rows)
│   │   ├── circumflex_tdk.csv         # Circumflex benchmark - TDK Standard (760 rows)
│   │   ├── circumflex_dd.csv          # Circumflex benchmark - DD Standard (446 rows)
│   │   ├── proper_nouns_apostrophe.csv # Proper nouns & apostrophe inflection (2,684 rows)
│   │   ├── abbreviations_segmentation.csv # Abbreviations & boundaries (408 rows)
│   │   └── turkspell_curated_deep_affix.csv # Deep agglutination stress test (2,039 rows)
│   ├── corpora/                       # Domain text corpora (see Corpora Provenance below)
│   │   ├── wiki_corpus.txt            # Bundled Turkish Wikipedia corpus (174,414 tokens, CC BY-SA 4.0)
│   │   ├── news_corpus.txt            # Optional local news corpus (gitignored; excluded due to copyright)
│   │   └── magazine_corpus.txt        # Optional local magazine corpus (gitignored; excluded due to copyright)
│   └── references/
│       └── tdk_circumflex.json        # Mandatory circumflex definitions
│
├── tools/                             # Dataset compilation, fetch, & curation scripts
│   ├── fetch_dictionaries.py          # On-demand fetcher for third-party baseline dictionaries
│   ├── build_turkspell_v3.py          # Deterministic V3 compiler & zero-leakage gate
│   ├── build_turkspell_v2.py          # Deterministic V2 compiler & collision gate
│   ├── build_proper_nouns_dataset.py  # Proper nouns & apostrophe compiler
│   ├── build_abbreviations_dataset.py # Abbreviations & trseg-41 compiler
│   ├── build_circumflex_benchmarks.py # TDK vs DD circumflex dataset compiler
│   ├── build_extended_corpora.py      # News & Wikipedia corpus fetcher/compiler
│   ├── mine_natural_errata.py         # Empirical errata & pseudo-word trap generator
│   ├── clean_and_curate_benchmarks.py # Dataset sanitization helpers
│   └── clean_mukayese_datasets.py     # Mukayese cleanup utility
│
├── results/                           # Benchmark outputs (gitignored except .gitkeep)
│   └── drops/                         # Granular linguistic failure logs (*_drops.txt)
│
└── external_dictionaries/             # Downloaded baseline Hunspell dictionaries (gitignored; see README)
    └── README.md
```

---

## Benchmark Suites

| Suite Key | Suite Name | Description | Key Metrics |
|---|---|---|---|
| `v3` / `flagship` | **Turkspell Benchmark v3 (TURK-FIDELITY)** | **Flagship Benchmark** with 50,000 zero-leakage clean controls (+1,000 DD variants), 50,000 misspelled pairs across 8 balanced slices, 1,500 overgeneration traps, and dual TDK & DD standards. | Precision, Recall, F1, Top-1/3/5, MRR, Overgen Security |
| `v2` / `turkspell_v2` | **Turkspell Benchmark v2** | Legacy flagship combining 10,000 clean controls (+723 DD variants), up to 14,952 misspelled pairs across 7 balanced slices, and dual TDK & DD standards. | Precision, Recall, F1, Top-1/3/5, MRR |
| `proper_nouns` / `ner` | **Proper Nouns & Apostrophe Inflection** | Evaluates proper names, cities, countries, acronyms, apostrophe inflections, consonant voicing orthography, and TDK unhyphenated plural/derivational rules (`Türkler`, `İstanbullu`, `Türkçe`) across 2,684 tokens. | Precision, Recall, F1, Top-1/3/5, MRR |
| `abbreviations` / `trseg` | **Abbreviations & Boundaries (trseg-41)** | Tests dotted abbreviations (`vb.`, `Dr.`, `Prof.`), acronym punctuation (`TBMM` vs `T.B.M.M.`), suffix rules (`yy.da` vs `yy.'da`), and sentence-boundary casing across 408 tokens. | Precision, Recall, F1, Top-1/3/5, MRR |
| `circumflex` | **Circumflex (Şapka)** | Tests `â`, `î`, `û` handling under strict TDK rules (760 tokens) vs Dil Derneği standards (446 tokens) with homographs excluded. | Precision, Recall, F1, Top-1/3/5, MRR |
| `mukayese` | **Mukayese (Original & Clean)** | Evaluates academic Mukayese V1 and V2 datasets both in original form (10,000 rows each) and curated clean form (V1: 9,419 rows; V2: 7,655 rows). | Precision, Recall, F1, Top-1/3/5, MRR |
| `gold` | **Official Turkspell Gold V4** | Evaluates TDK-only (2,091 tokens) and dual-standard TDK + Dil Derneği (2,159 tokens) accuracy on synthetic and derived vocabulary. | Precision, Recall, F1, Top-1/3/5, MRR |
| `deep_affix` | **Deep Affixation Stress Test** | Evaluates long, heavily agglutinated Turkish wordforms (2,039 tokens). | Precision, Recall, F1, Top-1/3/5, MRR |
| `corpus` | **Multi-Domain Corpus Coverage & Speed** | Evaluates vocabulary coverage, throughput, and footprint on the bundled Wikipedia corpus (`wiki_corpus.txt`, 174k tokens), plus optional local `news_corpus.txt` and `magazine_corpus.txt` corpora when present. | Token Coverage (%), Unique Vocab (%), F1, Size (MB), Time (s) |

---

## Standard Metrics

- **Detection Precision (%)**: $\frac{\text{True Positives}}{\text{True Positives} + \text{False Positives}} \times 100$ — measures whether correctly spelled words are accepted without false alarms.
- **Detection Recall (%)**: $\frac{\text{True Positives}}{\text{True Positives} + \text{False Negatives}} \times 100$ — measures the percentage of misspelled words successfully flagged as typos.
- **Error Detection F1 (%)**: Harmonic mean of Precision and Recall.
- **Top-1 / Top-3 / Top-5 Accuracy (%)**: Percentage of sampled misspelled words where the expected correction appears in the top $N$ suggestions.
- **MRR (Mean Reciprocal Rank)**: Average reciprocal rank of the expected suggestion ($\frac{1}{\text{rank}}$).
- **Keystroke Savings (KS %)**: Percentage of manual typing effort saved by selecting the correct suggestion within the top 5 candidates.

---

## Benchmark Leaderboard Results

All results below are from the full `--suite all --dict all --sample-size 1000 --seed 42` run (full-set detection across every token; suggestion ranking evaluated on 1,000 sampled misspelled words per subset on Windows 11 with Hunspell CLI + native Windows Spell API).

### 1. Turkspell Benchmark v3 — Flagship TDK Standard (50,000 Clean + 50,000 Misspelled)

| Dictionary | Precision (%) | Recall (%) | F1 (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| [**Turkspell (TDK)**](https://github.com/selimsum/turkspell) | **100.00** | **100.00** | **100.00** | **81.80** | **92.80** | **95.10** | **0.874** | 49.9 |
| [**Turkspell (Universal)**](https://github.com/selimsum/turkspell) | **100.00** | 98.72 | 99.36 | 80.20 | 91.10 | 93.60 | 0.859 | 45.4 |
| [**Turkspell (DD)**](https://github.com/selimsum/turkspell) | 99.80 | 98.72 | 99.26 | 80.10 | 91.00 | 93.50 | 0.858 | 46.8 |
| [**hunspell-tr-moz**](https://github.com/selimsum/hunspell-tr-moz) | 91.66 | 94.36 | 92.99 | 49.70 | 61.80 | 64.90 | 0.561 | 94.1 |
| **Windows Spell API (tr-TR)** | 89.02 | 95.28 | 92.05 | 63.90 | 71.80 | 73.20 | 0.679 | **13.1** |
| [**tdd-ai**](https://github.com/tdd-ai/hunspell-tr) | 90.54 | 93.17 | 91.83 | 49.30 | 60.80 | 63.60 | 0.553 | 38.5 |
| [**harunzafer**](https://github.com/harunzafer/hunspell-tr) | 76.91 | 94.85 | 84.94 | 39.40 | 46.00 | 47.00 | 0.427 | 66.9 |
| [**vdemir**](https://github.com/vdemir/hunspell-tr) | 70.54 | 95.26 | 81.06 | 33.80 | 40.40 | 41.20 | 0.371 | 27.1 |

### 2. Turkspell Benchmark v3 — Dual-Standard / Dil Derneği (51,000 Clean + 50,000 Misspelled)

| Dictionary | Precision (%) | Recall (%) | F1 (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| [**Turkspell (Universal)**](https://github.com/selimsum/turkspell) | **100.00** | 98.72 | **99.36** | 80.10 | 91.00 | 93.50 | 0.858 | 48.0 |
| [**Turkspell (TDK)**](https://github.com/selimsum/turkspell) | 98.59 | **100.00** | 99.29 | **81.80** | **92.90** | **95.20** | **0.875** | 40.8 |
| [**Turkspell (DD)**](https://github.com/selimsum/turkspell) | 99.80 | 98.72 | 99.26 | 80.20 | 91.10 | 93.60 | 0.859 | 40.9 |
| [**hunspell-tr-moz**](https://github.com/selimsum/hunspell-tr-moz) | 91.66 | 94.36 | 92.99 | 49.70 | 61.80 | 64.90 | 0.561 | 77.3 |
| **Windows Spell API (tr-TR)** | 88.17 | 95.28 | 91.59 | 63.90 | 71.80 | 73.20 | 0.679 | **11.5** |
| [**tdd-ai**](https://github.com/tdd-ai/hunspell-tr) | 89.41 | 93.17 | 91.25 | 49.30 | 60.80 | 63.60 | 0.553 | 48.3 |
| [**harunzafer**](https://github.com/harunzafer/hunspell-tr) | 75.95 | 94.85 | 84.35 | 39.40 | 46.00 | 47.00 | 0.427 | 55.7 |
| [**vdemir**](https://github.com/vdemir/hunspell-tr) | 69.68 | 95.26 | 80.49 | 33.80 | 40.40 | 41.20 | 0.371 | 30.8 |

### 3. Turkspell Benchmark v3 — Affix Overgeneration Traps (1,500 Pseudo-words)

All 8 evaluated engines ([Turkspell](https://github.com/selimsum/turkspell) (`Universal` / `TDK` / `DD`), [harunzafer](https://github.com/harunzafer/hunspell-tr), [hunspell-tr-moz](https://github.com/selimsum/hunspell-tr-moz), [tdd-ai](https://github.com/tdd-ai/hunspell-tr), [vdemir](https://github.com/vdemir/hunspell-tr), and `Windows Spell API (tr-TR)`) achieved **100.00% Security Rate** (0.00% false acceptance across 1,500 impossible pseudo-words).

### 4. Turkspell Benchmark v2 — Flagship (TDK) & Dual-Standard (DD)

| Dictionary | V2 Flagship F1 (%) | V2 Flagship Top-1 (%) | V2 DD F1 (%) | V2 DD Top-1 (%) |
|---|:---:|:---:|:---:|:---:|
| [**Turkspell (Universal)**](https://github.com/selimsum/turkspell) | **99.46** | **83.80** | **99.32** | **82.70** |
| [**Turkspell (DD)**](https://github.com/selimsum/turkspell) | **99.46** | **83.80** | **99.32** | **82.70** |
| [**Turkspell (TDK)**](https://github.com/selimsum/turkspell) | 99.43 | **83.80** | 97.15 | 74.80 |
| [**hunspell-tr-moz**](https://github.com/selimsum/hunspell-tr-moz) | 94.12 | 60.50 | 94.60 | 62.60 |
| [**tdd-ai**](https://github.com/tdd-ai/hunspell-tr) | 92.60 | 59.30 | 91.42 | 54.20 |
| **Windows Spell API (tr-TR)** | 91.14 | 66.80 | 90.59 | 63.80 |
| [**harunzafer**](https://github.com/harunzafer/hunspell-tr) | 87.17 | 49.40 | 86.39 | 44.30 |
| [**vdemir**](https://github.com/vdemir/hunspell-tr) | 84.08 | 44.20 | 83.62 | 40.60 |

### 5. Specialized Linguistic & Academic Suites

| Suite | Best Turkspell Profile | Prec (%) | Rec (%) | F1 (%) | Top-1 (%) | Top-3 (%) | MRR | Best Competitor (F1 %) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|---|
| **Proper Nouns & Apostrophe** | **Turkspell (TDK)** | 99.38 | **75.30** | **85.68** | **70.10** | **73.00** | **0.717** | Windows Spell API (83.87) |
| **Abbreviations & Boundaries** | **Turkspell (Universal / DD)** | **100.00** | **74.58** | **85.44** | 34.32 | **36.86** | **0.367** | Windows Spell API (73.13) |
| **Circumflex (TDK Standard)** | **Turkspell (TDK)** | **100.00** | **72.37** | **83.97** | **72.11** | **72.37** | **0.722** | Windows Spell API (28.73) |
| **Circumflex (DD Standard)** | **Turkspell (DD)** | **100.00** | **97.31** | **98.64** | **97.31** | **97.31** | **0.973** | [hunspell-tr-moz](https://github.com/selimsum/hunspell-tr-moz) (65.66) |
| **Mukayese V1 (Clean)** | **Turkspell (TDK)** | **99.57** | **100.00** | **99.78** | 73.40 | 91.50 | 0.828 | [hunspell-tr-moz](https://github.com/selimsum/hunspell-tr-moz) (99.09) |
| **Mukayese V2 (Clean)** | **Turkspell (TDK)** | **99.55** | **100.00** | **99.77** | 63.10 | 72.80 | 0.681 | [hunspell-tr-moz](https://github.com/selimsum/hunspell-tr-moz) (99.34) |
| **Gold V4 (TDK-only)** | **Turkspell (TDK)** | **100.00** | **100.00** | **100.00** | **79.50** | **84.50** | **0.820** | [hunspell-tr-moz](https://github.com/selimsum/hunspell-tr-moz) (94.73) |
| **Gold V4 (TDK + DD)** | **Turkspell (Universal)** | **100.00** | 99.90 | **99.95** | **79.00** | **83.90** | **0.814** | [hunspell-tr-moz](https://github.com/selimsum/hunspell-tr-moz) (94.74) |
| **Deep Affixation Stress Test** | **Turkspell (TDK)** | **100.00** | **100.00** | **100.00** | 75.50 | 81.00 | 0.783 | [harunzafer](https://github.com/harunzafer/hunspell-tr) (99.97) |

### 6. Multi-Domain Corpus Coverage (Magazine, News, Wikipedia) & Footprint

> **Note:** Wikipedia coverage (`wiki_corpus.txt`) runs directly out of the box. The Magazine and News columns below reflect runs executed with those local corpora prior to public release (see [Corpora Provenance, Copyright & Licensing](#corpora-provenance-copyright--licensing)).

| Dictionary | Magazine Token Cov (%) | News Token Cov (%) | Wiki Token Cov (%) | Aggregate F1 (%) | `.aff` Size | `.dic` Size | Total Size |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| [**Turkspell (Universal)**](https://github.com/selimsum/turkspell) | 92.53 | 88.68 | 88.03 | 83.07 | 1.23 MB | 8.11 MB | **9.34 MB** |
| [**Turkspell (DD)**](https://github.com/selimsum/turkspell) | 92.40 | 88.66 | 87.75 | 82.78 | 1.23 MB | 7.70 MB | **8.93 MB** |
| [**Turkspell (TDK)**](https://github.com/selimsum/turkspell) | 92.21 | 88.31 | 87.59 | 82.44 | 1.30 MB | 7.19 MB | **8.50 MB** |
| [**hunspell-tr-moz**](https://github.com/selimsum/hunspell-tr-moz) | **95.07** | **95.38** | **95.00** | **88.75** | 31.79 MB | 1.30 MB | 33.10 MB |
| [**tdd-ai**](https://github.com/tdd-ai/hunspell-tr) | 94.36 | 95.03 | 94.00 | 87.93 | 2.35 MB | 34.54 MB | 36.88 MB |
| [**harunzafer**](https://github.com/harunzafer/hunspell-tr) | 92.87 | 91.74 | 89.65 | 84.96 | 0.24 MB | 9.00 MB | 9.24 MB |
| [**vdemir**](https://github.com/vdemir/hunspell-tr) | 92.20 | 91.44 | 88.88 | 82.71 | 0.77 MB | 7.25 MB | **8.02 MB** |
| **Windows Spell API (tr-TR)** | 91.84 | 88.32 | 87.34 | 81.28 | — | — | System |

---

## Third-Party Dictionaries & Upstream Licenses

Third-party competitor dictionaries are linked rather than redistributed in this repository. Use `python tools/fetch_dictionaries.py` to download them directly from upstream:

| Dictionary Name | Fetch Key | Upstream Repository | License | Notes |
|---|---|---|---|---|
| **harunzafer** | `harunzafer` | [github.com/harunzafer/hunspell-tr](https://github.com/harunzafer/hunspell-tr) | **MIT** | Prebuilt `.aff`/`.dic` mirrored via [wooorm/dictionaries](https://github.com/wooorm/dictionaries/tree/main/dictionaries/tr) |
| **hunspell-tr-moz** | `selimsum` | [github.com/selimsum/hunspell-tr-moz](https://github.com/selimsum/hunspell-tr-moz) | **MPL-2.0** | Mozilla-derived Turkish Hunspell dictionary |
| **tdd-ai** | `tdd-ai` | [github.com/tdd-ai/hunspell-tr](https://github.com/tdd-ai/hunspell-tr) | **MPL-2.0** | Turkish Data Depository Hunspell dictionary |
| **vdemir** | `vdemir` | [github.com/vdemir/hunspell-tr](https://github.com/vdemir/hunspell-tr) | **CC BY-NC-ND 4.0** | Non-commercial / no-derivatives license upstream |

---

## Corpora Provenance, Copyright & Licensing

Only openly redistributable text is committed in `data/corpora/`. Two larger corpora used during local evaluation (`magazine_corpus.txt` and `news_corpus.txt`) are **excluded from this public repository** (and listed in `.gitignore`) due to copyright restrictions:

- **`wiki_corpus.txt` (Included — CC BY-SA 4.0):**
  - **How it was obtained:** 174,414 tokens compiled from 50 Turkish Wikipedia articles fetched via the Wikimedia API (`https://tr.wikipedia.org/w/api.php`) using [`tools/build_extended_corpora.py`](tools/build_extended_corpora.py).
  - **License:** Licensed under **[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)** (not MIT), with attribution to Turkish Wikipedia contributors (`https://tr.wikipedia.org`).

- **`magazine_corpus.txt` (Excluded — Publisher Copyright):**
  - **How it was obtained:** 1,765,168 tokens extracted locally from published Turkish popular science, culture, and essay magazine issues.
  - **Why it is not included:** The source articles remain under their original publishers' copyright and cannot be redistributed publicly.
  - **Local use:** `CorpusCoverageSuite` automatically detects `data/corpora/magazine_corpus.txt` if you place your own local UTF-8 text corpus at that path.

- **`news_corpus.txt` (Excluded — Unlicensed / Publisher Copyright):**
  - **How it was obtained:** 173,567 tokens streamed from the academic [`batubayk/TR-News`](https://huggingface.co/datasets/batubayk/TR-News) dataset (Baykara & Güngör, 2022) via [`tools/build_extended_corpora.py`](tools/build_extended_corpora.py).
  - **Why it is not included:** Upstream `TR-News` does not declare an open redistribution license and consists of full-text newspaper articles owned by their respective publishers.
  - **Local use:** Researchers can generate `data/corpora/news_corpus.txt` locally on demand (gitignored) by running `python tools/build_extended_corpora.py`.

---

## Dataset Regeneration (`tools/`)

All active benchmark CSVs under `data/active/` and `data/corpora/wiki_corpus.txt` are pre-built, and the V2/V3 datasets are versioned with SHA-256 verification manifests (`data/active/v2/manifest.json`, `data/active/v3/manifest.json`).

If you wish to regenerate datasets deterministically from scratch:
- Datasets that require only local Python code (`build_proper_nouns_dataset.py`, `build_abbreviations_dataset.py`) run standalone.
- `build_extended_corpora.py` builds `wiki_corpus.txt` from Wikimedia APIs and optionally generates `news_corpus.txt` locally from Hugging Face (`batubayk/TR-News`).
- Authority-backed dataset compilers (`build_turkspell_v3.py`, `build_turkspell_v2.py`, `build_circumflex_benchmarks.py`) read authority wordlists from `TURKSPELL_REPO/raw_data/`.

---

## Running Unit Tests

The test suite verifies dataset integrity (including SHA-256 checksums and single-word token contracts), metrics, mutations, CLI argument resolution, reporter formatting, and runner behavior, and runs standalone on any PC without requiring `TURKSPELL_REPO`:

```bash
python -m pytest -v
```

---

## Attribution & Third-Party Dataset Notices

- **Mukayese (`mukayese_v1_*` & `mukayese_v2_*`):** Derived from the `TRSPELL-10` spell-checking benchmark in [alisafaya/mukayese](https://github.com/alisafaya/mukayese), released under the **MIT License** (`Copyright (c) 2021 Mukayese NLP Group`). If you use the Mukayese benchmark suites in academic work, please cite:
  > Ali Safaya, Emirhan Kurtuluş, Arda Goktogan, and Deniz Yuret. 2022. *Mukayese: Turkish NLP Strikes Back*. In Findings of the Association for Computational Linguistics: ACL 2022, pages 846–863, Dublin, Ireland. Association for Computational Linguistics. ([ACL Anthology](https://aclanthology.org/2022.findings-acl.69) / [DOI: 10.18653/v1/2022.findings-acl.69](https://doi.org/10.18653/v1/2022.findings-acl.69))

---

## License

Code and benchmark datasets created for this repository are released under the [MIT License](LICENSE) (Copyright (c) 2026 Selim Şumlu). The bundled Mukayese datasets (`data/active/mukayese_*.csv`) remain under the MIT License (Copyright (c) 2021 Mukayese NLP Group). `data/corpora/wiki_corpus.txt` is separately licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with attribution to Turkish Wikipedia contributors.
