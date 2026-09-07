# -*- coding: utf-8 -*-
"""Morphological inflector and frequency-weighted vocabulary sampler for Turkish.

Provides:
  - Natural noun and verb inflections adhering to vowel and consonant harmony
  - Zipf frequency weighting using corpus frequencies (when available)
  - Tier categorization (Tier-1 High: >5k, Tier-2 Mid: 500-5k, Tier-3 Long-tail: <500)
"""
import json
import os
from typing import Dict, List, Optional, Tuple

VOWELS_BACK = set("aıouâû")
VOWELS_FRONT = set("eiöüî")
VOWELS = VOWELS_BACK | VOWELS_FRONT
UNVOICED_CONSONANTS = set("fstkçşhp")


def is_back_vowel(word: str) -> bool:
    """Return True if last vowel is a back vowel (a, ı, o, u)."""
    for ch in reversed(word.lower()):
        if ch in VOWELS_BACK:
            return True
        if ch in VOWELS_FRONT:
            return False
    return True


def last_vowel(word: str) -> str:
    for ch in reversed(word.lower()):
        if ch in VOWELS:
            return ch
    return "e"


def inflect_noun(noun: str) -> List[Tuple[str, str]]:
    """Generate common valid inflections for a regular Turkish noun.
    Returns list of (inflected_form, suffix_description).
    """
    n = noun.strip()
    if not n or len(n) < 2 or " " in n:
        return []

    low = n.lower()
    back = is_back_vowel(low)
    ends_vowel = low[-1] in VOWELS
    ends_unvoiced = low[-1] in UNVOICED_CONSONANTS

    forms = []

    # 1. Plural: -lar / -ler
    plural = n + ("lar" if back else "ler")
    forms.append((plural, "plural"))

    # 2. Locative: -da / -de (or -ta / -te after unvoiced)
    loc_vowel = "a" if back else "e"
    loc_cons = "t" if ends_unvoiced else "d"
    locative = n + loc_cons + loc_vowel
    forms.append((locative, "locative"))

    # Plural + Locative
    plural_loc = plural + ("da" if back else "de")
    forms.append((plural_loc, "plural+locative"))

    # 3. Ablative: -dan / -den (or -tan / -ten)
    abl_cons = "t" if ends_unvoiced else "d"
    ablative = n + abl_cons + loc_vowel + "n"
    forms.append((ablative, "ablative"))

    # Plural + Ablative
    plural_abl = plural + ("dan" if back else "den")
    forms.append((plural_abl, "plural+ablative"))

    # 4. Dative: -a / -e (or -ya / -ye after vowel)
    dat_vowel = "a" if back else "e"
    dat_buffer = "y" if ends_vowel else ""
    # Consonant softening for p, ç, t, k at end of stem before vowel
    # In Turkish, 't' rarely softens (mostly only native roots like kanat, geçit, kilit, umut, yoğurt, kurt).
    # Loanwords ending in t (imaret, tadilat, sanat, devlet, millet, saat, vb.) NEVER soften.
    T_SOFTENING_WORDS = {
        "kanat", "geçit", "kilit", "umut", "armut", "yoğurt", "kurt",
        "senet", "sepet", "öğüt", "taşıt", "yakıt", "anıt", "bölüt"
    }
    stem_soft = n
    if len(low) > 2:
        if low.endswith("p"):
            stem_soft = n[:-1] + ("B" if n[-1].isupper() else "b")
        elif low.endswith("ç"):
            stem_soft = n[:-1] + ("C" if n[-1].isupper() else "c")
        elif low.endswith("t") and low in T_SOFTENING_WORDS:
            stem_soft = n[:-1] + ("D" if n[-1].isupper() else "d")
        elif low.endswith("k") and not low.endswith("nk") and low not in ("hukuk", "ahlak", "merak", "ittifak", "tebrik"):
            stem_soft = n[:-1] + ("Ğ" if n[-1].isupper() else "ğ")

    dative = (n + dat_buffer + dat_vowel) if ends_vowel else (stem_soft + dat_vowel)
    forms.append((dative, "dative"))

    # 5. Possessive 1pl: -ımız / -imiz / -umuz / -ümüz (adheres to 4-way vowel harmony)
    lv = last_vowel(low)
    if ends_vowel:
        pos_v = "ı" if lv in "aı" else "i" if lv in "ei" else "u" if lv in "ou" else "ü"
        poss_1pl = n + "m" + pos_v + "z"
    else:
        suffix = "ımız" if lv in "aı" else "imiz" if lv in "ei" else "umuz" if lv in "ou" else "ümüz"
        poss_1pl = stem_soft + suffix
    forms.append((poss_1pl, "possessive_1pl"))

    return forms


def inflect_verb(verb_root: str) -> List[Tuple[str, str]]:
    """Generate common valid inflections for a Turkish verb root (e.g. gel, yap, gör).
    Returns list of (inflected_form, tense_description).
    """
    v = verb_root.strip()
    if not v or len(v) < 2 or " " in v:
        return []

    low = v.lower()
    back = is_back_vowel(low)
    ends_vowel = low[-1] in VOWELS
    ends_unvoiced = low[-1] in UNVOICED_CONSONANTS

    forms = []

    # 1. Past tense 3sg: -dı/-di/-du/-dü or -tı/-ti/-tu/-tü
    lv = last_vowel(low)
    pv = "ı" if lv in "aı" else "i" if lv in "ei" else "u" if lv in "ou" else "ü"
    pc = "t" if ends_unvoiced else "d"
    past_3sg = v + pc + pv
    past_1pl = past_3sg + "k"
    forms.append((past_3sg, "past_3sg"))
    forms.append((past_1pl, "past_1pl"))

    # 2. Future tense 3sg: -acak / -ecek
    fv = "acak" if back else "ecek"
    f_buf = "y" if ends_vowel else ""
    future_3sg = v + f_buf + fv
    forms.append((future_3sg, "future_3sg"))

    # 3. Progressive: -ıyor / -iyor / -uyor / -üyor
    if ends_vowel:
        v_stem = v[:-1]
    else:
        v_stem = v
    prog_v = "ı" if lv in "aı" else "i" if lv in "ei" else "u" if lv in "ou" else "ü"
    prog_3sg = v_stem + prog_v + "yor"
    # Note: in Turkish -yor is back/rounded, so 1pl is always -yoruz (e.g. geliyoruz, gidiyoruz)
    prog_1pl = prog_3sg + "uz"
    forms.append((prog_3sg, "prog_3sg"))
    forms.append((prog_1pl, "prog_1pl"))

    return forms


def load_frequency_dict(freq_path: str) -> Dict[str, int]:
    """Load JSON frequency table if file exists, else return empty dict."""
    if os.path.exists(freq_path):
        try:
            with open(freq_path, "r", encoding="utf-8", errors="ignore") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def categorize_frequency(freq: int) -> str:
    """Classify token into frequency tier."""
    if freq >= 5000:
        return "tier1_high"
    elif freq >= 500:
        return "tier2_mid"
    else:
        return "tier3_longtail"
