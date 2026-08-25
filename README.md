# Turkspell Benchmarks

Standalone benchmark suite for comparing Turkish Hunspell dictionaries.
Extracted from the turkspell repo so evaluation is independent of dictionary
development.

## Layout

- `benchmark/` — pipeline code (generator, mutators, collision filter, runner)
- `dataset/turkspell_bench_v3/` — committed dataset (misspelled + clean + manifest)
- `results/` — per-dictionary JSON + `summary.md`
- `external_dictionaries/` — competitor `.dic/.aff` downloads

## Requirements

- Python 3.11+ (`pip install pytest` for tests)
- `hunspell` CLI on PATH
- The turkspell checkout at `C:\gemini\turkspell` (or set `TURKSPELL_REPO`)
  — used read-only, as the dictionary under test and for raw inputs
  (authority wordlists, rejected_words.csv)

## Quick start

```bash
# evaluate all dictionaries
python benchmark/run_benchmark.py

# smoke test
python benchmark/run_benchmark.py --only turkspell --limit 100

# regenerate dataset (deterministic)
python benchmark/generate_dataset.py --check
```

See `benchmark/README.md` for methodology, fairness rules, and limitations.
