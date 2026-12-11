# Bundled Baseline Hunspell Dictionaries

This directory contains four open-source Turkish Hunspell dictionary baselines tracked in the repository so anyone can run comparative benchmarks immediately after cloning:

| Folder | Dictionary | Description |
|---|---|---|
| `harunzafer/` | `harunzafer` (`tr_TR.aff` / `tr_TR.dic`) | Classic Turkish Hunspell dictionary |
| `selimsum/` | `selimsum/hunspell-tr-moz` (`tr.aff` / `tr.dic`) | Mozilla-derived Turkish Hunspell dictionary with static affix tables |
| `tdd-ai/` | `tdd-ai` (`tr_TR.aff` / `tr_TR.dic`) | Large surface-form Turkish Hunspell dictionary |
| `vdemir/` | `vdemir` (`tr_TR.aff` / `tr_TR.dic`) | Lightweight Turkish Hunspell dictionary |

## Benchmarking Your Own Dictionary

You do not need to copy files into this folder to benchmark your own dictionary—pass a `.dic` file or folder directly via `--dict`:

```bash
python run.py --suite v3 --dict /path/to/your/tr.dic
```

Alternatively, placing a subfolder containing `<name>.aff` and `<name>.dic` inside `external_dictionaries/` will automatically register it under `--dict competitors` and `--dict all`.
