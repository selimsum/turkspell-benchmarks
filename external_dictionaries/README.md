# Third-Party Baseline Hunspell Dictionaries

Third-party Hunspell dictionary binaries are **not** committed to this repository so each upstream project retains its own repository, versioning, and license boundaries.

## Supported Baseline Dictionaries

| Key | Upstream Repository | License | Description |
|---|---|---|---|
| `harunzafer` | [harunzafer/hunspell-tr](https://github.com/harunzafer/hunspell-tr) | **MIT** | Classic Turkish Hunspell dictionary (prebuilt `.aff`/`.dic` mirrored via [wooorm/dictionaries](https://github.com/wooorm/dictionaries/tree/main/dictionaries/tr)) |
| `selimsum` | [selimsum/hunspell-tr-moz](https://github.com/selimsum/hunspell-tr-moz) | **MPL-2.0** | Mozilla-derived Turkish Hunspell dictionary |
| `tdd-ai` | [tdd-ai/hunspell-tr](https://github.com/tdd-ai/hunspell-tr) | **MPL-2.0** | Turkish Data Depository Hunspell dictionary |
| `vdemir` | [vdemir/hunspell-tr](https://github.com/vdemir/hunspell-tr) | **CC BY-NC-ND 4.0** | Wordlist-based Turkish Hunspell dictionary (non-commercial / no-derivatives upstream) |

## Downloading Baselines On Demand

Use [`tools/fetch_dictionaries.py`](../tools/fetch_dictionaries.py) to fetch any or all baselines (along with each upstream `LICENSE` file) into this gitignored directory:

```bash
# List available baselines and licenses
python tools/fetch_dictionaries.py --list

# Download all baseline dictionaries
python tools/fetch_dictionaries.py

# Download a single baseline (e.g., tdd-ai)
python tools/fetch_dictionaries.py tdd-ai
```

## Benchmarking Your Own Dictionary

You do not need to place files inside this folder to benchmark your own dictionary—pass any `.dic` file or folder directly via `--dict`:

```bash
python run.py --suite v3 --dict /path/to/your/tr.dic
```
