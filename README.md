# turkspell-benchmarks

Benchmarking suite for comparing Turkish Hunspell spellers, including [Turkspell](https://github.com/selimsum/turkspell) and other third-party dictionaries.

This repo is a sibling of `turkspell/` and expects to be checked out next to it:

```
gemini/
├── turkspell/          ← the main dictionary repo (tr.aff, tr.dic live here)
└── turkspell-benchmarks/   ← this repo
```

## Repository Structure

```
turkspell-benchmarks/
├── benchmarks/                     # Benchmark scripts
│   ├── run_complete_benchmark.py   # Full detection + correction benchmark (official test sets)
│   ├── benchmark_spellers.py       # Corpus coverage benchmark (magazine corpus)
│   └── benchmark_utf8.py           # UTF-8 flag variant verification
├── data/                           # Corpora and test sets
│   ├── magazine_corpus.txt
│   ├── wiki_corpus.txt
│   ├── official_test_fixed.csv
│   ├── official_test_v2_fixed.csv
│   └── ...
├── external_dictionaries/          # Competitor Hunspell dictionaries
│   ├── tdd-ai/
│   ├── harunzafer/
│   ├── selimsum/
│   └── vdemir/
├── spell-checking-and-correction/  # Evaluation sub-repo and result JSONs
└── tools/
    └── spellcheck_magazine.py      # Magazine corpus spellcheck analysis tool
```

## Requirements

- Python 3.8+
- `hunspell` available on `PATH`
- The `turkspell/` repo checked out as a sibling directory (for `tr.aff`/`tr.dic`)

## Running Benchmarks

All scripts are run from the repo root or from within `benchmarks/`.

### Full detection + correction benchmark (official test sets)

```bash
python benchmarks/run_complete_benchmark.py
```

Evaluates detection precision/recall/F1 and correction accuracy across all available dictionaries.

### Magazine corpus coverage

```bash
python benchmarks/benchmark_spellers.py
```

Measures how many tokens from a real-world magazine corpus each speller recognizes.

### UTF-8 flag variant verification

```bash
python benchmarks/benchmark_utf8.py
```

Verifies that `tr_utf8.aff`/`tr_utf8.dic` produces identical results to the baseline `tr.aff`/`tr.dic`.

## Dictionary Path Convention

Benchmark scripts resolve the Turkspell dictionary automatically via:

```python
TURKSPELL_DIR = Path(__file__).parent.parent.parent / 'turkspell'
```

This assumes `turkspell/` and `turkspell-benchmarks/` are siblings. If your layout differs, set the `TURKSPELL_DIR` variable manually in the script.
