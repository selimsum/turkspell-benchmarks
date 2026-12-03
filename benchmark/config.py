# -*- coding: utf-8 -*-
"""Turkspell Benchmarks Configuration and Registry.

Single source of truth for benchmark dataset paths, external dictionary
registries, output directories, and execution defaults.
"""
import os
import sys
import shutil
from pathlib import Path

# Base directory for turkspell-benchmarks repository
BASE_DIR = Path(__file__).parent.parent.resolve()

# Ensure hunspell is in PATH on Windows if installed via winget
if sys.platform == "win32" and not shutil.which("hunspell"):
    winget_pkg_dir = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages")
    if os.path.exists(winget_pkg_dir):
        for root, dirs, files in os.walk(winget_pkg_dir):
            if "hunspell.exe" in files:
                os.environ["PATH"] = root + os.pathsep + os.environ.get("PATH", "")
                break


# Turkspell main repo directory (defaults to sibling checkout)
_sibling_turkspell = BASE_DIR.parent / "turkspell"
_nested_turkspell = BASE_DIR / "turkspell"
_default_turkspell = (
    _sibling_turkspell
    if _sibling_turkspell.exists() or not _nested_turkspell.exists()
    else _nested_turkspell
)
TURKSPELL_REPO = Path(
    os.environ.get("TURKSPELL_REPO", str(_default_turkspell))
).resolve()

# --- Data Directories ---
DATA_DIR = BASE_DIR / "data"
ACTIVE_DATA_DIR = DATA_DIR / "active"
CORPORA_DIR = DATA_DIR / "corpora"
REFERENCES_DIR = DATA_DIR / "references"
ARCHIVE_DIR = DATA_DIR / "archive"

# Output directories
RESULTS_DIR = BASE_DIR / "results"
DROPS_DIR = RESULTS_DIR / "drops"
REPORTS_DIR = DROPS_DIR  # Backwards-compatible alias for drops directory
EXTERNAL_DICTS_DIR = BASE_DIR / "external_dictionaries"

# Ensure essential output directories exist
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
DROPS_DIR.mkdir(parents=True, exist_ok=True)

# --- Generator parameters (for benchmark/generate_dataset.py) ---
SEED = 20260824
SAMPLE_SIZE = 2500
SLICES = {
    "corpus_real": 0.40,
    "keyboard": 0.20,
    "diacritic": 0.20,
    "phonetic": 0.20,
}
RAW = os.path.join(TURKSPELL_REPO, "raw_data")
AUTHORITY_FILES = [
    os.path.join(RAW, "tdk_words.txt"),
    os.path.join(RAW, "tdk_words_new.txt"),
    os.path.join(RAW, "dil_dernegi_words.txt"),
]
REJECTED_CSV = os.path.join(RAW, "rejected_words.csv")
OSCAR_FREQUENCIES = os.path.join(RAW, "oscar_10m_corpus_frequencies.json")
ZEMBEREK_LEXICON = os.path.join(TURKSPELL_REPO, "lexicons", "zemberek_lexicon.json")
ENGLISH_WORDS = os.path.join(TURKSPELL_REPO, "training", "english_words_large.txt")
OUTPUT_DIR = str(ACTIVE_DATA_DIR / "v2")
TURKSPELL_DICT_DIR = (
    TURKSPELL_REPO / "dist" / "turkspell-universal"
    if (TURKSPELL_REPO / "dist" / "turkspell-universal").exists()
    else (
        TURKSPELL_REPO / "dist" / "turkspell-v0.6-universal"
        if (TURKSPELL_REPO / "dist" / "turkspell-v0.6-universal").exists()
        else TURKSPELL_REPO
    )
)

# --- Active Canonical Datasets ---
DATASETS = {
    # Turkspell Benchmark v3 (TURK-FIDELITY Flagship)
    "v3_clean": ACTIVE_DATA_DIR / "v3" / "bench_v3_clean.csv",
    "v3_misspelled_tdk": ACTIVE_DATA_DIR / "v3" / "bench_v3_misspelled_tdk.csv",
    "v3_misspelled_dd": ACTIVE_DATA_DIR / "v3" / "bench_v3_misspelled_dd.csv",
    "v3_clean_dd_variants": ACTIVE_DATA_DIR / "v3" / "bench_v3_clean_dd_variants.csv",
    "v3_overgeneration": ACTIVE_DATA_DIR / "v3" / "bench_v3_overgeneration.csv",
    "v3_manifest": ACTIVE_DATA_DIR / "v3" / "manifest.json",
    # Turkspell Benchmark v2 (Flagship)
    "v2_clean": ACTIVE_DATA_DIR / "v2" / "bench_v2_clean.csv",
    "v2_misspelled_tdk": ACTIVE_DATA_DIR / "v2" / "bench_v2_misspelled_tdk.csv",
    "v2_misspelled_dd": ACTIVE_DATA_DIR / "v2" / "bench_v2_misspelled_dd.csv",
    "v2_clean_dd_variants": ACTIVE_DATA_DIR / "v2" / "bench_v2_clean_dd_variants.csv",
    "v2_manifest": ACTIVE_DATA_DIR / "v2" / "manifest.json",
    # Gold v4 suites
    "gold_v4_tdk_only": ACTIVE_DATA_DIR / "gold_v4_tdk_only.csv",
    "gold_v4_tdk_dd": ACTIVE_DATA_DIR / "gold_v4_tdk_dd.csv",
    # Mukayese clean academic suites
    "mukayese_v1_clean": ACTIVE_DATA_DIR / "mukayese_v1_clean.csv",
    "mukayese_v2_clean": ACTIVE_DATA_DIR / "mukayese_v2_clean.csv",
    "mukayese_v1_original": ACTIVE_DATA_DIR / "mukayese_v1_original.csv",
    "mukayese_v2_original": ACTIVE_DATA_DIR / "mukayese_v2_original.csv",
    # Specialized circumflex suites
    "circumflex_tdk": ACTIVE_DATA_DIR / "circumflex_tdk.csv",
    "circumflex_dd": ACTIVE_DATA_DIR / "circumflex_dd.csv",
    # Agglutination / deep affix stress test
    "curated_deep_affix": ACTIVE_DATA_DIR / "turkspell_curated_deep_affix.csv",
    # Proper Nouns & Apostrophe inflections (NER-based)
    "proper_nouns": ACTIVE_DATA_DIR / "proper_nouns_apostrophe.csv",
    # Abbreviations & Sentence Boundaries (trseg-41)
    "abbreviations": ACTIVE_DATA_DIR / "abbreviations_segmentation.csv",
    # Extended Multi-domain corpora
    "news_corpus": CORPORA_DIR / "news_corpus.txt",
    "wiki_corpus": CORPORA_DIR / "wiki_corpus.txt",
    # Corpus coverage
    "magazine_corpus": CORPORA_DIR / "magazine_corpus.txt",
    # Turkspell Benchmark v1 (Legacy Unified Flagship)
    "v1_clean": ACTIVE_DATA_DIR / "v1" / "bench_v1_clean.csv",
    "v1_misspelled_tdk": ACTIVE_DATA_DIR / "v1" / "bench_v1_misspelled_tdk.csv",
    "v1_misspelled_dd": ACTIVE_DATA_DIR / "v1" / "bench_v1_misspelled_dd.csv",
    "v1_clean_dd_variants": ACTIVE_DATA_DIR / "v1" / "bench_v1_clean_dd_variants.csv",
    "v1_manifest": ACTIVE_DATA_DIR / "v1" / "manifest.json",
}

OUTPUT_DIR_V1 = str(ACTIVE_DATA_DIR / "v1")
OUTPUT_DIR_V2 = str(ACTIVE_DATA_DIR / "v2")
OUTPUT_DIR_V3 = str(ACTIVE_DATA_DIR / "v3")

# --- Backward-Compatibility Path Aliases ---
LEGACY_DATASET_ALIASES = {
    "turkspell_v2_clean.csv": DATASETS["v2_clean"],
    "turkspell_v2_misspelled_tdk.csv": DATASETS["v2_misspelled_tdk"],
    "turkspell_v2_misspelled_dd.csv": DATASETS["v2_misspelled_dd"],
    "turkspell_v1_clean.csv": DATASETS["v1_clean"],
    "turkspell_v1_misspelled_tdk.csv": DATASETS["v1_misspelled_tdk"],
    "turkspell_v1_misspelled_dd.csv": DATASETS["v1_misspelled_dd"],
    "benchmark_tdk_only_v4.csv": DATASETS["gold_v4_tdk_only"],
    "benchmark_tdk_dd_v4.csv": DATASETS["gold_v4_tdk_dd"],
    "official_test_v1_clean.csv": DATASETS["mukayese_v1_clean"],
    "official_test_v2_clean.csv": DATASETS["mukayese_v2_clean"],
    "benchmark_circumflex_tdk.csv": DATASETS["circumflex_tdk"],
    "benchmark_circumflex_dd.csv": DATASETS["circumflex_dd"],
    "turkspell_benchmark_curated.csv": DATASETS["curated_deep_affix"],
    "magazine_corpus.txt": DATASETS["magazine_corpus"],
}


def resolve_dataset_path(path_or_key) -> Path:
    """Resolve a dataset key, filename, or Path to an active dataset path."""
    if isinstance(path_or_key, Path) and path_or_key.exists():
        return path_or_key
    key = str(path_or_key)
    if key in DATASETS and DATASETS[key].exists():
        return DATASETS[key]
    filename = Path(key).name
    if filename in LEGACY_DATASET_ALIASES and LEGACY_DATASET_ALIASES[filename].exists():
        return LEGACY_DATASET_ALIASES[filename]
    fallback = DATA_DIR / filename
    if fallback.exists():
        return fallback
    return Path(key)


def get_turkspell_dictionaries() -> dict:
    """Return dictionary bases for Turkspell variations in sibling checkout."""
    dicts = {}
    
    # Universal Profile (Default edition)
    for folder in ["turkspell-universal", "turkspell-v0.6-universal"]:
        univ_profile = TURKSPELL_REPO / "dist" / folder / "tr"
        if Path(str(univ_profile) + ".aff").exists():
            dicts["Turkspell (Universal)"] = str(univ_profile)
            break
    if "Turkspell (Universal)" not in dicts and (TURKSPELL_REPO / "tr.aff").exists() and (TURKSPELL_REPO / "tr.dic").exists():
        dicts["Turkspell (Universal)"] = str(TURKSPELL_REPO / "tr")

    # TDK profile
    for folder in ["turkspell-tdk", "turkspell-v0.6-tdk"]:
        tdk_profile = TURKSPELL_REPO / "dist" / folder / "tr"
        if Path(str(tdk_profile) + ".aff").exists():
            dicts["Turkspell (TDK)"] = str(tdk_profile)
            break
    if "Turkspell (TDK)" not in dicts and (TURKSPELL_REPO / "tr.aff").exists():
        dicts["Turkspell (TDK)"] = str(TURKSPELL_REPO / "tr")
    
    # DD Profile in dist/
    for folder in ["turkspell-dd", "turkspell-v0.6-dd"]:
        dd_profile = TURKSPELL_REPO / "dist" / folder / "tr"
        if Path(str(dd_profile) + ".aff").exists():
            dicts["Turkspell (DD)"] = str(dd_profile)
            break
        
    return dicts


def get_system_spellcheckers() -> dict:
    """Return platform-native spell checker engines available on the host OS."""
    from benchmark.win_spell import (
        DEFAULT_WINSPELL_LANG,
        WINSPELL_DISPLAY_NAME,
        WINSPELL_PREFIX,
        is_winspell_supported,
    )

    engines = {}
    if is_winspell_supported(DEFAULT_WINSPELL_LANG):
        engines[WINSPELL_DISPLAY_NAME] = f"{WINSPELL_PREFIX}{DEFAULT_WINSPELL_LANG}"
    return engines


def get_competitor_dictionaries() -> dict:
    """Return dictionary bases for installed external/competitor engines."""
    dicts = _get_external_competitor_dictionaries()
    dicts.update(get_system_spellcheckers())
    return dicts


def _get_external_competitor_dictionaries() -> dict:
    """Return dictionary bases for installed external/competitor dictionaries."""
    dicts = {}
    if not EXTERNAL_DICTS_DIR.is_dir():
        return dicts

    # Well-known mapping for cleaner display names
    display_names = {
        "harunzafer": "harunzafer",
        "selimsum": "selimsum/hunspell-tr-moz",
        "tdd-ai": "tdd-ai",
        "vdemir": "vdemir",
    }

    for name in sorted(os.listdir(EXTERNAL_DICTS_DIR)):
        if "turkspell" in name.lower():
            continue
        sub = EXTERNAL_DICTS_DIR / name
        if not sub.is_dir():
            continue
        # Find .dic and matching .aff
        for root, _d, files in os.walk(sub):
            dic_files = [f for f in files if f.endswith(".dic")]
            if dic_files:
                base_name = dic_files[0][:-4]
                aff_file = base_name + ".aff"
                if (Path(root) / aff_file).exists():
                    dict_base = str(Path(root) / base_name)
                    disp = display_names.get(name, name)
                    dicts[disp] = dict_base
                    break
    return dicts


def get_available_dictionaries(group: str = "all") -> dict:
    """Return dictionary bases filtered by group ('turkspell', 'competitors', or 'all')."""
    turkspell_dicts = get_turkspell_dictionaries()
    competitor_dicts = get_competitor_dictionaries()
    
    if group == "turkspell":
        return turkspell_dicts
    elif group == "competitors":
        return competitor_dicts
    else:
        combined = dict(turkspell_dicts)
        combined.update(competitor_dicts)
        return combined
