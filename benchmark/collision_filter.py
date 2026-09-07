# -*- coding: utf-8 -*-
"""Collision filter: is a candidate 'typo' actually valid in ANY compared
dictionary or reference lexicon? If yes, it must be excluded from the
benchmark (a dictionary correctly accepting a real word is not an error).

Reference universe:
  - TDK + tdk_new + Dil Derneği authority lists
  - Zemberek morphological lexicon stems
  - every competitor .dic found in external_dictionaries/
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from benchmark import config
from benchmark.lexicons import tlc, load_authority_index


def _load_zemberek_stems() -> set:
    stems = set()
    if not os.path.exists(config.ZEMBEREK_LEXICON):
        return stems
    with open(config.ZEMBEREK_LEXICON, encoding="utf-8") as f:
        data = json.load(f)
    # zemberek_lexicon.json format: list of entries with 'lemma' key
    if isinstance(data, list):
        for entry in data:
            if isinstance(entry, dict) and entry.get("lemma"):
                stems.add(tlc(str(entry["lemma"]).strip()))
            elif isinstance(entry, str):
                stems.add(tlc(entry.strip()))
    return stems


def parse_dic(path: str) -> set:
    """Parse a Hunspell .dic: first line count, then word/flags lines."""
    words = set()
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f):
                if i == 0 and line.strip().isdigit():
                    continue
                head = line.split("/")[0].strip()
                if head:
                    words.add(tlc(head))
    except OSError:
        pass
    return words


def load_reference_universe() -> set:
    """Union of everything that counts as 'a real word' for filtering."""
    idx = load_authority_index(config.AUTHORITY_FILES)
    universe = idx["exact"] | _load_zemberek_stems()
    if os.path.isdir(config.EXTERNAL_DICTS_DIR):
        for root, _dirs, files in os.walk(config.EXTERNAL_DICTS_DIR):
            for fn in files:
                if fn.endswith(".dic"):
                    universe |= parse_dic(os.path.join(root, fn))
    return universe


class CollisionFilter:
    def __init__(self, extra_valid: set = None):
        self.universe = load_reference_universe()
        if extra_valid:
            self.universe |= {tlc(w) for w in extra_valid}
        self._speller_cache = {}
        self._ref_dicts = [
            os.path.join(config.EXTERNAL_DICTS_DIR, "harunzafer", "tr_TR").replace("\\", "/"),
            os.path.join(config.TURKSPELL_DICT_DIR, "tr").replace("\\", "/"),
            os.path.join(config.EXTERNAL_DICTS_DIR, "vdemir", "tr_TR").replace("\\", "/")
        ]

    def is_valid_anywhere(self, word: str, check_speller: bool = False) -> bool:
        w = tlc(word.strip())
        if w in self.universe:
            return True
        if not check_speller:
            return False
        if w in self._speller_cache:
            return self._speller_cache[w]
            
        is_valid = False
        for d in self._ref_dicts:
            if os.path.exists(d + ".dic"):
                try:
                    import subprocess
                    p = subprocess.run(
                        ["hunspell", "-d", d, "-l"],
                        input=w + "\n",
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=5
                    )
                    if w not in {line.strip() for line in p.stdout.splitlines()}:
                        is_valid = True
                        break
                except Exception:
                    pass
                    
        self._speller_cache[w] = is_valid
        return is_valid

    def filter_valid_batch(self, words: list) -> set:
        """Find any words in the batch that are accepted by ANY reference speller.
        Runs in a single fast streaming pass per dictionary.
        """
        accepted = set()
        words_clean = [tlc(w.strip()) for w in words if w.strip()]
        if not words_clean:
            return accepted

        # 1. Check in-memory universe
        for w in words_clean:
            if w in self.universe:
                accepted.add(w)

        # 2. Batch check against dictionaries
        for d in self._ref_dicts:
            if os.path.exists(d + ".dic"):
                try:
                    import subprocess
                    p = subprocess.run(
                        ["hunspell", "-d", d, "-l"],
                        input="\n".join(words_clean) + "\n",
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=30,
                    )
                    flagged = {line.strip().lower() for line in p.stdout.splitlines() if line.strip()}
                    for w in words_clean:
                        if w not in flagged:
                            accepted.add(w)
                except Exception:
                    pass
        return accepted


if __name__ == "__main__":
    cf = CollisionFilter()
    print(f"Reference universe size: {len(cf.universe):,}")
    for w in ["ev", "kitap", "yanliz", "degil", "tesekkur", "xyzq"]:
        print(f"  {w:12s} valid_anywhere={cf.is_valid_anywhere(w)}")
