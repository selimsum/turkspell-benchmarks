# Turkspell Benchmarks

Modern, multi-dimensional benchmark suite for evaluating and comparing Turkish Hunspell dictionaries and spell checking engines.

Turkspell Benchmarks provides standardized linguistic accuracy evaluations, stress tests, real-world corpus coverage analysis, and suggestion ranking benchmarks.

---

## Architecture and Directory Layout

```
turkspell-benchmarks/
├── run.py                             # Unified CLI runner (interactive or flags)
├── README.md                          # Benchmark suite guide and documentation
├── .gitignore                         # Configured ignores for drops reports & cache
│
├── benchmark/                         # Core benchmark package
│   ├── config.py                      # Centralized path & dictionary registry
│   ├── cli.py                         # Argument parsing & interactive prompt handlers
│   ├── runner.py                      # Streaming detection (-l) & parallel suggestion (-a)
│   ├── metrics.py                     # Standard Precision, Recall, F1, Top-1/3/5, MRR
│   ├── reporter.py                    # Formatted tables, JSON outputs, drops logger
│   ├── suites/                        # Modular benchmark suite implementations
│   │   ├── turkspell_v2.py            # Turkspell Benchmark v2 (Flagship: 25k tokens)
│   │   ├── turkspell_v1.py            # Turkspell Benchmark v1 (Legacy Flagship: 12k tokens)
│   │   ├── gold_v4.py                 # Official Turkspell Gold V4 (TDK-only & TDK+DD)
│   │   ├── mukayese.py                # Mukayese Clean (V1 & V2)
│   │   ├── circumflex.py              # Circumflex (Şapka) TDK vs Dil Derneği standard
│   │   └── corpus_coverage.py         # Magazine corpus token coverage & speed
│   └── generator/                     # Deterministic dataset generator
│
├── data/                              # Structured benchmark data repository
│   ├── active/                        # Active canonical benchmark datasets
│   │   ├── v2/                        # Turkspell Benchmark v2 Flagship (25,000 tokens)
│   │   │   ├── bench_v2_clean.csv
│   │   │   ├── bench_v2_misspelled_tdk.csv
│   │   │   ├── bench_v2_misspelled_dd.csv
│   │   │   ├── bench_v2_clean_dd_variants.csv
│   │   │   └── manifest.json
│   │   ├── v1/                        # Turkspell Benchmark v1 Legacy (~12.4k tokens)
│   │   │   ├── bench_v1_clean.csv
│   │   │   ├── bench_v1_misspelled_tdk.csv
│   │   │   ├── bench_v1_misspelled_dd.csv
│   │   │   ├── bench_v1_clean_dd_variants.csv
│   │   │   └── manifest.json
│   │   ├── gold_v4_tdk_only.csv       # Modern TDK-only synthetic benchmark
│   │   ├── gold_v4_tdk_dd.csv         # Modern TDK + Dil Derneği dual-standard benchmark
│   │   ├── mukayese_v1_clean.csv      # Curated Mukayese V1 (no loanwords/errors)
│   │   ├── mukayese_v2_clean.csv      # Curated Mukayese V2 (no English/dirty tokens)
│   │   ├── circumflex_tdk.csv         # Circumflex benchmark (TDK Standard)
│   │   ├── circumflex_dd.csv          # Circumflex benchmark (Dil Derneği Standard)
│   │   └── turkspell_curated_deep_affix.csv # Deep agglutination stress test
│   ├── corpora/                       # Raw text corpora
│   │   └── magazine_corpus.txt        # Magazine corpus for vocabulary coverage
│   ├── references/                    # Authority metadata
│   │   └── tdk_circumflex.json        # Mandatory circumflex definitions
│   └── archive/                       # Historical datasets (v1..v4, uncleaned raw)
│
├── results/                           # Benchmark execution outputs & analysis
│   ├── <timestamp>_<suite>.json       # Programmatic JSON metrics
│   ├── <timestamp>_<suite>_report.txt # Full benchmark run reports
│   ├── latest_report.txt              # Quick inspection of latest run
│   └── drops/                         # Granular linguistic failure logs (*_drops.txt)
│
└── external_dictionaries/             # External competitor dictionaries (gitignored)
    ├── harunzafer/
    ├── selimsum/                      # selimsum/hunspell-tr-moz
    ├── tdd-ai/
    └── vdemir/
```

---

## Quick Start

### 1. Interactive Mode (Recommended)
Simply run `python run.py`. If arguments are omitted, the CLI interactively prompts you to choose the test suite and dictionary configuration:

```bash
python run.py
```

### 2. Direct CLI Commands

```bash
# Run flagship Turkspell Benchmark v2 (default)
python run.py --suite v2

# Run complete benchmark suite across all dictionaries
python run.py --suite all --dict all

# Run specific suite filter (e.g. v2, v1, gold, circumflex, mukayese, or corpus)
python run.py --suite v2
python run.py --suite circumflex
python run.py --suite mukayese

# Run fast smoke test (e.g. 50 words)
python run.py --suite v2 --limit 50

# Run official Gold V4 suite on Turkspell Gold (legacy)
python run.py --suite gold --dict turkspell

# Run Circumflex (Şapka) benchmark
python run.py --suite circumflex

# Run Mukayese Clean academic benchmark
python run.py --suite mukayese

# Run real-world corpus vocabulary coverage & speed test
python run.py --suite corpus

# Run complete leaderboard comparison (all suites, all dictionaries)
python run.py --suite all --dict all
```

---

## Benchmark Suites

| Suite Key | Suite Name | Description | Key Metric |
|---|---|---|---|
| `v2` / `turkspell_v2` | **Turkspell Benchmark v2** | **Flagship benchmark (25,000 tokens)** combining 10,000 stratified verified clean controls, 15,000 misspelled test cases across 7 balanced slices, zero-collision sanitization gate, and dual TDK & DD standards. | Precision, Recall, F1 & Top-1 / Top-3 / Top-5 Accuracy |
| `v1` / `turkspell_v1` | **Turkspell Benchmark v1** | Legacy flagship benchmark merging empirical web typos, 6-axis linguistic slices, deep affixation, and dual TDK & DD standards (~12.4k tokens). | Precision, Recall, F1 & Top-1 / Top-3 / Top-5 Accuracy |
| `gold` | **Official Turkspell Gold V4** | Evaluates TDK-only and dual-standard (TDK + Dil Derneği) accuracy on synthetic and derived vocabulary. | Detection F1, Top-1 / Top-3 Accuracy |
| `mukayese` | **Mukayese Clean (Academic)** | Curated versions of academic test sets V1 and V2, purged of non-Turkish words and conflicting annotations. | Precision, Recall, F1, Top-1 Accuracy |
| `circumflex`| **Circumflex (Şapka)** | Tests handling of â, î, û comparing strict TDK standards against Dil Derneği standards with clean controls. | Precision & Top-1 Suggestion Rank |
| `corpus` | **Corpus Coverage & Speed** | Evaluates vocabulary coverage, throughput, and footprint on `magazine_corpus.txt`. | Token Coverage (%) & Duration (s) |

---

## Standard Metrics

- **Detection Precision (%)**: $\frac{\text{True Positives}}{\text{True Positives} + \text{False Positives}} \times 100$
  Measures whether correctly spelled words are accepted without false alarms.
- **Detection Recall (%)**: $\frac{\text{True Positives}}{\text{True Positives} + \text{False Negatives}} \times 100$
  Measures the percentage of misspelled words successfully flagged as typos.
- **Error Detection F1 (%)**: Harmonic mean of Precision and Recall.
- **Top-1 / Top-3 / Top-5 Accuracy (%)**: Percentage of misspelled words where the expected correction appears in the top $N$ suggestions.
- **MRR (Mean Reciprocal Rank)**: Average reciprocal rank of the expected suggestion ($\frac{1}{\text{rank}}$).

---

## Output Reports

- **Terminal Comparison Tables**: Aligned ASCII tables printed immediately upon completion.
- **JSON Results**: Persisted to `results/<timestamp>_<suite>.json` for programmatic consumption.
- **Detailed Drops Reports**: Automatically written to `results/drops/<dictionary>_<suite>_drops.txt`. Each file lists:
  1. False Positives (clean words erroneously flagged as errors).
  2. False Negatives (misspelled words erroneously accepted).
  3. Suggestion Drops (failed Top-1 suggestions with actual returned list).

---

## 🏆 Benchmark Leaderboard Results

### 1. Turkspell Benchmark v2 (Flagship: TDK Standard - 25,000 Tokens)
| Dictionary | Precision (%) | Recall (%) | F1 Score (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Turkspell v0.6 (TDK)** | **100.00** | **99.97** | **99.99** | **82.00** | **90.20** | **91.80** | **0.863** | 25.6 |
| **Turkspell v0.6 (Universal)** | **100.00** | **99.97** | **99.99** | 81.60 | 89.90 | 91.60 | 0.859 | 27.7 |
| **Turkspell v0.6 (DD)** | 99.91 | **99.97** | 99.94 | 81.40 | 89.70 | 91.30 | 0.857 | **25.1** |

### 2. Turkspell Benchmark v2 (Flagship: Dual-Standard / Dil Derneği - 25,000 Tokens)
| Dictionary | Precision (%) | Recall (%) | F1 Score (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Turkspell v0.6 (Universal)** | **99.99** | **99.97** | **99.98** | **81.50** | **89.30** | **91.00** | **0.857** | 26.7 |
| **Turkspell v0.6 (TDK)** | 99.95 | **99.97** | 99.96 | 81.20 | 88.10 | 89.60 | 0.849 | 31.8 |
| **Turkspell v0.6 (DD)** | 99.89 | **99.97** | 99.93 | 81.10 | 88.70 | 90.30 | 0.852 | 29.0 |

### 3. Turkspell Benchmark v1 (Legacy Flagship: Dual-Standard / Dil Derneği)
| Dictionary | Precision (%) | Recall (%) | F1 Score (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Turkspell v0.6 (DD)** | **100.00** | **99.93** | **99.96** | 77.10 | **84.40** | 85.70 | **0.809** | **28.4** |
| **Turkspell v0.6 (TDK)** | 99.93 | **99.93** | 99.93 | **77.20** | **84.40** | **85.80** | **0.809** | 29.1 |
| **Turkspell v0.6 (Universal)** | **100.00** | **99.93** | **99.96** | 76.90 | 84.20 | 85.60 | 0.807 | 31.3 |
| **selimsum/hunspell-tr-moz** | 87.57 | 96.83 | 91.96 | 49.60 | 63.70 | 66.60 | 0.568 | 63.9 |
| **tdd-ai** | 86.59 | 95.71 | 90.92 | 48.30 | 62.50 | 65.30 | 0.555 | 43.4 |
| **vdemir** | 74.30 | 97.48 | 84.33 | 39.50 | 46.70 | 48.00 | 0.432 | 24.5 |
| **harunzafer** | 78.49 | 96.96 | 86.75 | 35.20 | 41.60 | 43.00 | 0.386 | 41.3 |

### 4. Turkspell Benchmark v1 (Legacy Flagship: TDK Standard)
| Dictionary | Precision (%) | Recall (%) | F1 Score (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Turkspell v0.6 (TDK)** | **100.00** | **99.36** | **99.68** | **76.20** | **83.50** | **85.10** | **0.801** | 32.4 |
| **Turkspell v0.6 (Universal)** | **100.00** | **99.29** | **99.65** | **76.20** | **83.60** | **85.20** | **0.801** | **29.9** |
| **Turkspell v0.6 (DD)** | **100.00** | 99.29 | 99.65 | 76.00 | 83.30 | 84.60 | 0.798 | 31.3 |
| **selimsum/hunspell-tr-moz** | 87.57 | 96.21 | 91.69 | 49.20 | 63.60 | 66.70 | 0.567 | 57.6 |
| **tdd-ai** | 86.59 | 95.10 | 90.65 | 47.80 | 62.20 | 65.00 | 0.552 | 31.9 |
| **vdemir** | 74.46 | 97.02 | 84.25 | 38.80 | 46.30 | 47.70 | 0.427 | 18.5 |
| **harunzafer** | 78.59 | 96.45 | 86.61 | 35.60 | 42.10 | 43.60 | 0.390 | 33.2 |

### 2. Official Gold V4 (Dual-Standard: TDK + Dil Derneği)
| Dictionary | Precision (%) | Recall (%) | F1 Score (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Turkspell v0.6 (TDK)** | **100.00** | **99.12** | **99.56** | **64.60** | **68.70** | **69.70** | **0.667** | **26.4** |
| **selimsum/hunspell-tr-moz** | 99.79 | 90.33 | 94.83 | 50.40 | 59.30 | 61.20 | 0.551 | 53.2 |
| **vdemir** | 97.71 | 91.17 | 94.33 | 46.10 | 51.90 | 52.40 | 0.490 | 25.3 |
| **harunzafer** | 98.92 | 89.59 | 94.03 | 43.40 | 48.00 | 48.70 | 0.458 | 47.9 |
| **tdd-ai** | 99.63 | 86.76 | 92.75 | 49.90 | 58.30 | 59.60 | 0.541 | 27.4 |

### 3. Mukayese Clean (V1 & V2)
| Dataset | Precision (%) | Recall (%) | F1 Score (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Mukayese V1 (Clean)** | **100.00** | **99.38** | **99.69** | **63.80** | **82.30** | **84.90** | **0.731** | **30.7** |
| **Mukayese V2 (Clean)** | **100.00** | **99.18** | **99.59** | **57.00** | **65.20** | **68.30** | **0.617** | **28.4** |

### 4. Circumflex (Şapka) Standards
| Suite / Profile | Precision (%) | Recall (%) | F1 Score (%) | Top-1 (%) | Top-3 (%) | MRR | Nearest Competitor Top-1 |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Circumflex (Dil Derneği Standard)** | **100.00** | **98.13** | **99.06** | **97.20** | **98.13** | **0.977** | 23.36% (harunzafer) |
| **Circumflex (TDK Standard)** | **100.00** | **54.47** | **70.52** | **53.63** | **54.47** | **0.541** | 1.68% (selimsum) |

---

## 💾 Dictionary File Sizes & Footprint

| Dictionary Engine | .aff Rule Size | .dic Lexicon Size | Total Size | Stem Count | Architecture / Memory Profile |
|---|:---:|:---:|:---:|:---:|---|
| **Turkspell v0.6 (Universal)** | 10.61 MB | 8.06 MB | **18.67 MB** | 150,168 | Dynamic Chained Flags (optimized, fast startup) |
| **Turkspell v0.6 (TDK)** | 10.61 MB | 8.06 MB | **18.67 MB** | 150,079 | Strict TDK circumflex modeling |
| **Turkspell v0.6 (Dil Derneği)** | 10.61 MB | 7.99 MB | **18.60 MB** | 149,453 | Dil Derneği orthography standard |
| **selimsum/hunspell-tr-moz** | 31.79 MB | 1.30 MB | **33.10 MB** | 86,460 | Heavy static affix table (31+ MB rule file) |
| **tdd-ai** | 2.35 MB | 34.54 MB | **36.88 MB** | 75,909 | Bloated inflected surface forms (34+ MB lexicon) |
| **harunzafer** | 0.24 MB | 9.00 MB | **9.24 MB** | 371,169 | Unfiltered word dump (high false alarm rate) |
| **vdemir** | 0.77 MB | 7.25 MB | **8.02 MB** | ~160,000 | Limited rule coverage (low suggestion rank) |
