"""Turkspell Benchmark V3 configuration.

Single source of truth for dataset generation parameters.
The dataset is deterministic: same seed -> byte-identical output.

Path model: this repo (turkspell-benchmarks) is standalone. The dictionary
under test is referenced via TURKSPELL_REPO (env var or default sibling
checkout). Raw inputs that still live in the turkspell repo are read from
there; everything benchmark-owned lives here.
"""
import os

SEED = 20260824
SAMPLE_SIZE = 2500          # total misspelled entries (--full raises to 10000)

SLICES = {
    "corpus_real": 0.40,    # high-frequency words rejected by the OSCAR corpus
    "keyboard":    0.20,    # KEY-adjacency typos on valid authority words
    "diacritic":   0.20,    # ş->s, ğ->g ... ASCII-typing collapses
    "phonetic":    0.20,    # metathesis / silent-ğ / suffix reduction
}

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The turkspell dictionary checkout (for tr.dic/tr.aff and raw inputs).
TURKSPELL_REPO = os.environ.get(
    "TURKSPELL_REPO", os.path.join(os.path.dirname(BASE_DIR), "turkspell"))

# --- raw inputs (read from the turkspell repo; not modified by benchmarks) ---
RAW = os.path.join(TURKSPELL_REPO, "raw_data")
AUTHORITY_FILES = [
    os.path.join(RAW, "tdk_words.txt"),
    os.path.join(RAW, "tdk_words_new.txt"),
    os.path.join(RAW, "dil_dernegi_words.txt"),
]
REJECTED_CSV = os.path.join(RAW, "rejected_words.csv")
OSCAR_FREQUENCIES = os.path.join(RAW, "oscar_10m_corpus_frequencies.json")
ZEMBEREK_LEXICON = os.path.join(TURKSPELL_REPO, "lexicons",
                                "zemberek_lexicon.json")
ENGLISH_WORDS = os.path.join(TURKSPELL_REPO, "training",
                             "english_words_large.txt")

# --- dictionary under test ---
TURKSPELL_DICT_DIR = TURKSPELL_REPO   # contains tr.aff / tr.dic
EXTERNAL_DICTS_DIR = os.path.join(BASE_DIR, "external_dictionaries")

# --- outputs (owned by this repo) ---
OUTPUT_DIR = os.path.join(BASE_DIR, "dataset", "turkspell_bench_v3")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
