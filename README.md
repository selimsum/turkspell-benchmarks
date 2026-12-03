# Turkspell Benchmarks

Modern, multi-dimensional benchmark suite for evaluating and comparing Turkish Hunspell dictionaries and spell checking engines.

Turkspell Benchmarks provides standardized linguistic accuracy evaluations, deep agglutination stress tests, real-world corpus coverage analysis, and suggestion ranking benchmarks across dual institutional standards (**TDK** and **Dil Derneği**).

---

## Architecture and Directory Layout

```
turkspell-benchmarks/
├── run.py                             # Unified CLI runner (interactive or flags)
├── README.md                          # Benchmark suite guide and leaderboard
├── .gitignore                         # Configured ignores for drops reports & cache
│
├── benchmark/                         # Core benchmark package
│   ├── config.py                      # Centralized path & dictionary registry
│   ├── cli.py                         # Argument parsing & interactive prompt handlers
│   ├── runner.py                      # Streaming detection (-l) & parallel suggestion (-a)
│   ├── metrics.py                     # Standard Precision, Recall, F1, Top-1/3/5, MRR
│   ├── reporter.py                    # Formatted tables, JSON outputs, drops logger
│   ├── mutations.py                   # 6-axis deterministic Turkish typo mutators
│   ├── collision_filter.py            # Homograph & multi-dictionary collision filter
│   └── suites/                        # Modular benchmark suite implementations
│       ├── base.py                    # Round-robin slice-balanced CSV loader
│       ├── turkspell_v3.py            # Turkspell Benchmark v3 (TURK-FIDELITY Flagship)
│       ├── turkspell_v2.py            # Turkspell Benchmark v2 (Legacy Flagship)
│       ├── deep_affix.py              # Deep Affixation & Agglutination stress test
│       ├── gold_v4.py                 # Official Turkspell Gold V4 (TDK-only & TDK+DD)
│       ├── mukayese.py                # Mukayese Clean (Academic V1 & V2)
│       ├── circumflex.py              # Circumflex (Şapka) TDK vs Dil Derneği standard
│       ├── proper_nouns.py            # Proper Nouns & Apostrophe inflection (NER-based)
│       ├── abbreviations.py           # Abbreviations & Sentence boundaries (trseg-41)
│       └── corpus_coverage.py         # Multi-domain corpus coverage & speed (Magazine, News, Wiki)
│
├── data/                              # Structured benchmark data repository
│   ├── active/                        # Active sanitized canonical benchmark datasets
│   │   ├── v3/                        # Turkspell Benchmark v3 (TURK-FIDELITY)
│   │   │   ├── bench_v3_clean.csv             # 15,000 zero-leakage clean controls
│   │   │   ├── bench_v3_clean_dd_variants.csv # 1,000 Dil Derneği clean variants
│   │   │   ├── bench_v3_misspelled_tdk.csv    # 20,000 TDK misspelled test pairs (8 slices)
│   │   │   ├── bench_v3_misspelled_dd.csv     # 19,999 DD misspelled test pairs
│   │   │   ├── bench_v3_overgeneration.csv    # 1,500 affix overgeneration traps
│   │   │   └── manifest.json                  # Deterministic SHA-256 & slice counts
│   │   ├── v2/                        # Turkspell Benchmark v2 Flagship
│   │   │   ├── bench_v2_clean.csv             # 10,000 universal clean controls
│   │   │   ├── bench_v2_clean_dd_variants.csv # 723 Dil Derneği clean variants
│   │   │   ├── bench_v2_misspelled_tdk.csv    # 13,639 TDK misspelled test pairs
│   │   │   ├── bench_v2_misspelled_dd.csv     # 14,952 DD misspelled test pairs
│   │   │   └── manifest.json                  # Deterministic SHA-256 & slice counts
│   │   ├── gold_v4_tdk_only.csv       # Modern TDK-only synthetic benchmark (2,091 rows)
│   │   ├── gold_v4_tdk_dd.csv         # Modern TDK + DD dual-standard benchmark (2,159 rows)
│   │   ├── mukayese_v1_clean.csv      # Curated Mukayese V1 (9,419 rows)
│   │   ├── mukayese_v2_clean.csv      # Curated Mukayese V2 (7,655 rows)
│   │   ├── circumflex_tdk.csv         # Circumflex benchmark - TDK Standard (611 rows)
│   │   ├── circumflex_dd.csv          # Circumflex benchmark - DD Standard (419 rows)
│   │   ├── proper_nouns_apostrophe.csv # Proper nouns & apostrophe inflection benchmark (2,684 rows)
│   │   ├── abbreviations_segmentation.csv # Abbreviations & sentence boundaries (408 rows)
│   │   └── turkspell_curated_deep_affix.csv # Deep agglutination stress test (2,039 rows)
│   ├── corpora/                       # Raw multi-domain text corpora
│   │   ├── magazine_corpus.txt        # Magazine & essays corpus (1.76M tokens, 157.8k unique)
│   │   ├── news_corpus.txt            # News & media corpus (trnews: 180k tokens)
│   │   └── wiki_corpus.txt            # Wikipedia & academic corpus (trwiki: 182k tokens)
│   └── references/                    # Authority metadata
│       └── tdk_circumflex.json        # Mandatory circumflex definitions
│
├── tools/                             # Dataset compilation & curation scripts
│   └── build_turkspell_v2.py          # Deterministic V2 compiler & collision gate
│
├── results/                           # Benchmark execution outputs & analysis
│   ├── <timestamp>_<suite>.json       # Programmatic JSON metrics (with slice_metrics)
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
# Run next-gen flagship Turkspell Benchmark v3 (TURK-FIDELITY: 35k tokens, default)
python run.py --suite v3

# Run legacy flagship Turkspell Benchmark v2
python run.py --suite v2

# Run complete benchmark suite across all dictionaries
python run.py --suite all --dict all --non-interactive

# Run specific suite filter (v2, deep_affix, gold, circumflex, mukayese, or corpus)
python run.py --suite v2
python run.py --suite deep_affix
python run.py --suite circumflex
python run.py --suite mukayese
python run.py --suite gold
python run.py --suite corpus

# Run fast slice-balanced smoke test (e.g. 50 words)
python run.py --suite v2 --limit 50

# Evaluate all three Turkspell profiles (Universal, TDK, DD)
python run.py --suite v2 --dict turkspell_all
```

---

## Benchmark Suites

| Suite Key | Suite Name | Description | Key Metric |
|---|---|---|---|
| `v3` / `turkspell_v3` | **Turkspell Benchmark v3 (TURK-FIDELITY)** | **Next-Gen Flagship Benchmark** combining 15,000 zero-leakage clean controls (+1,000 DD variants), 20,000 authentic misspelled test cases across 8 balanced slices, 1,500 overgeneration trap tests, and dual TDK & DD standards. | Precision, Recall, F1, Top-1 / Top-3 / Top-5, MRR & Keystroke Savings (KS%) |
| `v2` / `turkspell_v2` | **Turkspell Benchmark v2** | **Legacy flagship benchmark** combining 10,000 universal clean controls (+723 DD variants), up to 14,952 misspelled test cases across 7 balanced slices, zero-collision sanitization gate, and dual TDK & DD standards. | Precision, Recall, F1 & Top-1 / Top-3 / Top-5 Accuracy |
| `deep_affix` | **Deep Affixation Stress Test** | Evaluates long, heavily agglutinated Turkish wordforms (2,039 tokens: 402 clean controls + 1,637 deep-affix typos). | Detection F1 & Top-1 / Top-5 Accuracy |
| `gold` | **Official Turkspell Gold V4** | Evaluates TDK-only (2,091 tokens) and dual-standard TDK + Dil Derneği (2,159 tokens) accuracy on synthetic and derived vocabulary. | Detection F1, Top-1 / Top-3 Accuracy |
| `mukayese` | **Mukayese Clean (Academic)** | Sanitized versions of academic test sets V1 (9,419 tokens) and V2 (7,655 tokens), purged of non-Turkish words and conflicting annotations. | Precision, Recall, F1, Top-1 Accuracy |
| `circumflex` | **Circumflex (Şapka)** | Tests handling of `â`, `î`, `û` comparing strict TDK standards (611 tokens) against Dil Derneği standards (419 tokens) with homographs removed. | Precision, Recall & Top-1 Suggestion Rank |
| `proper_nouns` / `ner` | **Proper Nouns & Apostrophe Inflection** | Evaluates proper names, cities, countries, acronyms, apostrophe inflections, consonant voicing orthography, and TDK unhyphenated plural/derivational rules (`Türkler`, `İstanbullu`, `Türkçe`) across 2,684 test tokens. | Precision, Recall, F1, Top-1 / Top-3 Accuracy |
| `abbreviations` / `trseg` | **Abbreviations & Boundaries (trseg-41)** | Tests dotted abbreviations (`vb.`, `Dr.`, `Prof.`), acronym punctuation (`TBMM` vs `T.B.M.M.`), suffix rules (`yy.da` vs `yy.'da`), and sentence boundary casing across 408 tokens. | Precision, Recall, F1, Top-1 / Top-3 Accuracy |
| `corpus` | **Multi-Domain Corpus Coverage & Speed** | Evaluates vocabulary coverage, throughput, and footprint across Magazine (1.76M tokens), News (`trnews`: 180k tokens), and Wikipedia (`trwiki`: 182k tokens) corpora with aggregate domain scoring. | Token Coverage (%), Unique Voc (%), Duration (s) |

---

## Standard Metrics

- **Detection Precision (%)**: $\frac{\text{True Positives}}{\text{True Positives} + \text{False Positives}} \times 100$
  Measures whether correctly spelled words are accepted without false alarms.
- **Detection Recall (%)**: $\frac{\text{True Positives}}{\text{True Positives} + \text{False Negatives}} \times 100$
  Measures the percentage of misspelled words successfully flagged as typos.
- **Error Detection F1 (%)**: Harmonic mean of Precision and Recall.
- **Top-1 / Top-3 / Top-5 Accuracy (%)**: Percentage of misspelled words where the expected correction appears in the top $N$ suggestions.
- **MRR (Mean Reciprocal Rank)**: Average reciprocal rank of the expected suggestion ($\frac{1}{\text{rank}}$).
- **Keystroke Savings (KS %)**: Percentage of manual typing effort saved by accepting the correct suggestion.

---

## 🏆 Benchmark Leaderboard Results

### 1. Turkspell Benchmark v3 — TURK-FIDELITY Flagship (TDK Standard: 15,000 Clean + 20,000 Misspelled)
| Dictionary | Precision (%) | Recall (%) | F1 Score (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Turkspell (DD)** | 98.86 | 92.21 | **95.42** | **67.90** | **77.20** | **78.90** | **0.726** | 40.4 |
| **Turkspell (TDK)** | 93.50 | **94.19** | 93.85 | 67.80 | 77.00 | 78.60 | 0.725 | 41.4 |
| **Turkspell (Universal)** | **99.02** | 91.84 | 95.29 | 67.40 | 76.90 | 78.50 | 0.722 | 40.7 |
| **selimsum/hunspell-tr-moz** | 92.83 | 89.11 | 90.94 | 45.90 | 58.60 | 61.20 | 0.525 | 76.4 |
| **tdd-ai** | 88.40 | 87.96 | 88.18 | 43.90 | 56.40 | 58.80 | 0.504 | 38.1 |
| **vdemir** | 75.02 | 90.71 | 82.12 | 38.60 | 46.30 | 47.60 | 0.426 | **28.4** |
| **harunzafer** | 78.92 | 90.16 | 84.17 | 38.50 | 45.90 | 47.10 | 0.422 | 54.9 |

### 2. Turkspell Benchmark v3 — Dual-Standard / Dil Derneği (16,000 Clean + 20,000 Misspelled)
| Dictionary | Precision (%) | Recall (%) | F1 Score (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Turkspell (TDK)** | 90.37 | **94.26** | 92.27 | **68.00** | **77.20** | **78.80** | **0.727** | 40.2 |
| **Turkspell (DD)** | 98.77 | 92.20 | **95.38** | 67.70 | 76.80 | 78.60 | 0.724 | 41.2 |
| **Turkspell (Universal)** | **99.00** | 91.90 | 95.32 | 67.10 | 76.40 | 78.10 | 0.718 | 39.4 |
| **selimsum/hunspell-tr-moz** | 92.77 | 89.13 | 90.91 | 44.60 | 57.70 | 60.80 | 0.516 | 71.6 |
| **tdd-ai** | 85.54 | 87.95 | 86.73 | 43.10 | 56.10 | 59.10 | 0.500 | 40.0 |
| **vdemir** | 72.43 | 90.70 | 80.55 | 38.30 | 46.70 | 48.60 | 0.428 | **27.1** |
| **harunzafer** | 76.19 | 90.16 | 82.59 | 39.20 | 47.60 | 49.10 | 0.435 | 57.4 |

### 3. Turkspell Benchmark v3 — Affix Overgeneration Security (1,500 Pseudo-words)
| Dictionary | Security Rate (%) | False Acceptance (%) | Rejected / Total | Notes |
|---|:---:|:---:|:---:|---|
| **selimsum/hunspell-tr-moz** | **100.00%** | **0.00%** | 1,500 / 1,500 | Fully static rules reject pseudo-affixes |
| **tdd-ai** | **100.00%** | **0.00%** | 1,500 / 1,500 | Static surface forms |
| **harunzafer** | **100.00%** | **0.00%** | 1,500 / 1,500 | Limited generative rules |
| **vdemir** | **100.00%** | **0.00%** | 1,500 / 1,500 | Restricted affixation |
| **Turkspell (Universal / TDK / DD)** | 98.47% | 1.53% | 1,477 / 1,500 | Highly productive chained flags; 23 recursive edge cases identified |
| Dictionary | Precision (%) | Recall (%) | F1 Score (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Turkspell (TDK)** | **100.00** | **100.00** | **100.00** | **84.80** | 91.40 | **93.10** | **0.883** | 36.6 |
| **Turkspell (DD)** | **100.00** | **100.00** | **100.00** | **84.80** | **91.60** | **93.10** | 0.882 | 38.6 |
| **Turkspell (Universal)** | **100.00** | **100.00** | **100.00** | 84.70 | 91.50 | 93.00 | 0.881 | 36.4 |
| **selimsum/hunspell-tr-moz** | 91.05 | 97.39 | 94.12 | 60.50 | 75.40 | 79.20 | 0.686 | 87.1 |
| **tdd-ai** | 89.69 | 95.70 | 92.60 | 59.30 | 73.40 | 76.90 | 0.669 | 47.6 |
| **harunzafer** | 78.93 | 97.32 | 87.17 | 49.40 | 57.50 | 59.60 | 0.537 | 79.2 |
| **vdemir** | 73.59 | 98.06 | 84.08 | 44.20 | 52.50 | 54.20 | 0.485 | **31.8** |

### 2. Turkspell Benchmark v2 — Dual-Standard / Dil Derneği (10,723 Clean + 14,952 Misspelled)
| Dictionary | Precision (%) | Recall (%) | F1 Score (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Turkspell (Universal)** | **100.00** | **100.00** | **100.00** | **83.10** | **91.30** | **93.10** | **0.873** | 37.9 |
| **Turkspell (DD)** | **100.00** | **100.00** | **100.00** | 83.00 | 91.20 | **93.10** | 0.872 | 36.2 |
| **Turkspell (TDK)** | 95.39 | **100.00** | 97.64 | 75.30 | 83.50 | 85.10 | 0.795 | 35.7 |
| **selimsum/hunspell-tr-moz** | 91.78 | 97.61 | 94.60 | 62.60 | 76.80 | 80.30 | 0.701 | 102.1 |
| **tdd-ai** | 87.21 | 96.05 | 91.42 | 54.20 | 67.40 | 70.50 | 0.612 | 60.6 |
| **harunzafer** | 77.51 | 97.56 | 86.39 | 44.30 | 51.90 | 54.00 | 0.484 | 60.9 |
| **vdemir** | 72.80 | 98.23 | 83.62 | 40.60 | 47.00 | 48.70 | 0.440 | **30.1** |

### 3. Circumflex (Şapka) Standards
| Suite / Dictionary | Precision (%) | Recall (%) | F1 Score (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **TDK Standard — Turkspell (TDK)** | **100.00** | **100.00** | **100.00** | **99.61** | **100.00** | **100.00** | **0.998** | 7.4 |
| **TDK Standard — selimsum (Best Competitor)** | 31.80 | 29.69 | 30.71 | 2.34 | 6.25 | 7.81 | 0.045 | 12.7 |
| **Dil Derneği Standard — Turkspell (DD)** | **100.00** | **100.00** | **100.00** | **100.00** | **100.00** | **100.00** | **1.000** | 5.5 |
| **Dil Derneği Standard — harunzafer (Best Competitor)** | 47.37 | 52.17 | 49.66 | 23.67 | 43.48 | 43.48 | 0.336 | 11.3 |

### 4. Mukayese Clean, Gold V4 & Deep Affixation
| Suite | Best Turkspell Profile | Precision (%) | Recall (%) | F1 Score (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Mukayese V1 (Clean)** | **Turkspell (TDK)** | **100.00** | **100.00** | **100.00** | **72.80** | **91.40** | **95.90** | **0.825** |
| **Mukayese V2 (Clean)** | **Turkspell (DD)** | **100.00** | **100.00** | **100.00** | **62.60** | **72.00** | **75.20** | **0.677** |
| **Gold V4 (TDK-only)** | **Turkspell (TDK)** | **100.00** | **100.00** | **100.00** | **78.80** | **84.00** | **84.30** | **0.814** |
| **Gold V4 (TDK + DD)** | **Turkspell (DD)** | **100.00** | **100.00** | **100.00** | **79.10** | **83.40** | **84.30** | **0.813** |
| **Deep Affixation Stress Test** | **Turkspell (TDK)** | **100.00** | **100.00** | **100.00** | **74.60** | **80.60** | **81.10** | **0.776** |

### 5. Corpus Vocabulary Coverage (Magazine: 1,765,168 Tokens)
| Dictionary | Token Coverage (%) | Unique Vocab (%) | F1 Score (%) | File Size (MB) | Time (s) |
|---|:---:|:---:|:---:|:---:|:---:|
| **Turkspell (Universal)** | 93.35 | 79.36 | 85.79 | 10.18 | 2.0 |
| **Turkspell (DD)** | 93.34 | 79.35 | 85.78 | 10.16 | 2.0 |
| **Turkspell (TDK)** | 92.82 | 78.38 | 84.99 | 9.27 | 2.2 |
| **selimsum/hunspell-tr-moz** | **95.07** | **83.94** | **89.16** | 33.10 | 2.1 |
| **tdd-ai** | 94.36 | 83.02 | 88.33 | 36.88 | 1.9 |
| **harunzafer** | 92.87 | 79.50 | 85.66 | 9.24 | **1.4** |
| **vdemir** | 92.20 | 75.99 | 83.31 | **8.02** | 1.8 |

---

## 💾 Dictionary File Sizes & Footprint

| Dictionary Engine | `.aff` Rule Size | `.dic` Lexicon Size | Total Size | Stem Count | Architecture / Memory Profile |
|---|:---:|:---:|:---:|:---:|---|
| **Turkspell (Universal)** | **1.14 MB** | 9.04 MB | **10.18 MB** | 141,614 | Single-Char UTF-8 Chained Flags (fast startup) |
| **Turkspell (TDK)** | **1.21 MB** | 8.05 MB | **9.27 MB** | 127,518 | Strict TDK orthography & circumflex modeling |
| **Turkspell (Dil Derneği)** | **1.14 MB** | 9.02 MB | **10.16 MB** | 141,291 | Dil Derneği orthography standard |
| **selimsum/hunspell-tr-moz** | 31.79 MB | 1.30 MB | **33.10 MB** | 86,460 | Heavy static affix table (31+ MB rule file) |
| **tdd-ai** | 2.35 MB | 34.54 MB | **36.88 MB** | 75,909 | Bloated inflected surface forms (34+ MB lexicon) |
