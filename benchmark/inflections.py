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


PALATAL_L_WORDS = {
    "alkol", "anormal", "ihtimal", "iptal", "santral", "rol", "gol", "hilal", "petrol",
    "kontrol", "sembol", "protokol", "ampul", "usul", "makul", "terminal", "kristal",
    "festival", "moral", "kemal", "meal", "sinyal", "lokal", "total", "spiral", "global",
    "radikal", "sosyal", "legal", "illegal", "orijinal", "kimyasal", "meşgul", "mesul",
    "mamul", "harf", "tropikal", "resmî", "ziraî", "askerî", "ticarî", "siyasî",
    "ikmal", "mineral", "jeotermal", "helal", "cemal", "işgal", "emsal", "tuval"
}

SYNCOPE_WORDS = {
    "akıl": "akl", "boyun": "boyn", "burun": "burn", "karın": "karn", "alın": "aln",
    "ağız": "ağz", "göğüs": "göğs", "omuz": "omz", "geniz": "genz", "ömür": "ömr",
    "emir": "emr", "devir": "devr", "şehir": "şehr", "nehir": "nehr", "fikir": "fikr",
    "zehir": "zehr", "vakit": "vakt", "nakit": "nakt", "nakil": "nakl", "şekil": "şekl", "cisim": "cism",
    "resim": "resm", "hüküm": "hükm", "zulüm": "zulm", "kısım": "kısm", "keyif": "keyf",
    "zihin": "zihn", "metin": "metn", "sabır": "sabr", "şükür": "şükr", "asıl": "asl",
    "nesil": "nesl", "isim": "ism", "kayıp": "kayb", "kutup": "kutb", "ufuk": "ufk"
}

T_SOFTENING_WORDS = {
    "kanat", "geçit", "kilit", "umut", "armut", "yoğurt", "kurt",
    "senet", "sepet", "öğüt", "taşıt", "yakıt", "anıt", "bölüt",
    "ceset", "cilt", "mucit", "mürit", "şerit", "kükürt"
}

# Monosyllabic nouns that strictly DO NOT soften (top->topa, çöp->çöpe, ip->ipe, ot->ota, tek->teke)
NON_SOFTENING_MONOSYLLABLES = {
    "top", "çöp", "ip", "sap", "hap", "tüp", "cop",
    "saç", "suç", "maç", "koç", "göç", "haç", "sac",
    "et", "ot", "at", "süt", "dut", "kat", "bot", "kart", "dert", "bask", "park", "kask",
    "ok", "kök", "yük", "çark", "türk", "kürk", "kırk", "bark", "börk",
    "hak", "halk", "mark", "kamp", "but", "şok", "tank", "folk", "link"
}

NON_SOFTENING_LOANWORDS = {
    "hukuk", "ahlak", "merak", "ittifak", "tebrik", "tahrik", "tasdik", "tatbik",
    "teşvik", "iştirak", "blok", "stok", "kask", "park", "bask", "mark", "arktik", "toksik",
    "kompakt", "evrak", "idrak", "iştikak", "infilak", "ittihaz", "ittisal"
}

def is_back_vowel(word: str) -> bool:
    """Return True if last vowel is a back vowel (a, ı, o, u), respecting palatal L inverse harmony."""
    low = word.lower()
    for pal in PALATAL_L_WORDS:
        if low == pal or low.endswith(pal):
            return False
    for ch in reversed(low):
        if ch in VOWELS_BACK:
            return True
        if ch in VOWELS_FRONT:
            return False
    return True


def last_vowel(word: str) -> str:
    low = word.lower()
    for pal in PALATAL_L_WORDS:
        if low == pal or low.endswith(pal):
            for ch in reversed(low):
                if ch in "ouû":
                    return "ü"
                if ch in "aıâeiöüî":
                    return "i"
            return "i"
    for ch in reversed(low):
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

    # Check if noun is a compound ending in 3sg possessive -(s)ı/-(s)i (e.g. demiryolu, gözlemevi, sualtı)
    is_possessive_compound = (
        low.endswith(("evi", "yolu", "başı", "üstü", "altı", "ötesi", "severlik", "severi", "birliği", "öncesi", "sonrası", "görüşü", "içi"))
        or (len(low) >= 6 and low.endswith(("ı", "i", "u", "ü")) and any(k in low for k in ("balığı", "taşı", "yüzü", "çiçeği", "ağacı", "kurtaranı", "severi", "birliği", "öncesi", "görüşü", "içi")))
    )

    # 1. Plural: -lar / -ler
    plural = n + ("lar" if back else "ler")
    forms.append((plural, "plural"))

    # 2. Locative: -da / -de (or -ta / -te after unvoiced; pronominal -nda / -nde after possessive compound)
    loc_vowel = "a" if back else "e"
    if is_possessive_compound:
        locative = n + "n" + ("da" if back else "de")
    else:
        loc_cons = "t" if ends_unvoiced else "d"
        locative = n + loc_cons + loc_vowel
    forms.append((locative, "locative"))

    # Plural + Locative
    plural_loc = plural + ("da" if back else "de")
    forms.append((plural_loc, "plural+locative"))

    # 3. Ablative: -dan / -den (or -tan / -ten; pronominal -ndan / -nden after possessive compound)
    if is_possessive_compound:
        ablative = n + "n" + ("dan" if back else "den")
    else:
        abl_cons = "t" if ends_unvoiced else "d"
        ablative = n + abl_cons + loc_vowel + "n"
    forms.append((ablative, "ablative"))

    # Plural + Ablative
    plural_abl = plural + ("dan" if back else "den")
    forms.append((plural_abl, "plural+ablative"))

    # 4. Dative: -a / -e (or -ya / -ye after vowel; pronominal -na / -ne after possessive compound)
    dat_vowel = "a" if back else "e"
    if is_possessive_compound:
        dative = n + "n" + dat_vowel
    elif low in SYNCOPE_WORDS:
        # Syncope drops interior vowel before vowel suffixes
        stem_sync = SYNCOPE_WORDS[low]
        dative = stem_sync + dat_vowel
    else:
        # Consonant softening for p, ç, t, k at end of stem before vowel
        stem_soft = n
        is_cluster = low.endswith(("rk", "sk", "lk", "tk", "mp", "pt", "kt", "ft"))
        if len(low) > 2 and low not in NON_SOFTENING_MONOSYLLABLES and low not in NON_SOFTENING_LOANWORDS and not is_cluster:
            if low.endswith("p"):
                stem_soft = n[:-1] + ("B" if n[-1].isupper() else "b")
            elif low.endswith("ç"):
                stem_soft = n[:-1] + ("C" if n[-1].isupper() else "c")
            elif low.endswith("t") and low in T_SOFTENING_WORDS:
                stem_soft = n[:-1] + ("D" if n[-1].isupper() else "d")
            elif low.endswith("nk") and low not in ("tank", "pank"):
                stem_soft = n[:-1] + ("G" if n[-1].isupper() else "g")
            elif low.endswith("k"):
                stem_soft = n[:-1] + ("Ğ" if n[-1].isupper() else "ğ")
            elif low.endswith("g") and low.endswith(("log", "gog")):
                stem_soft = n[:-1] + ("Ğ" if n[-1].isupper() else "ğ")

        dat_buffer = "y" if ends_vowel else ""
        dative = (n + dat_buffer + dat_vowel) if ends_vowel else (stem_soft + dat_vowel)
    forms.append((dative, "dative"))

    # 5. Possessive 1pl: -ımız / -imiz / -umuz / -ümüz
    lv = last_vowel(low)
    if is_possessive_compound:
        # Compound nouns already have possessive; 1pl is e.g. demiryolumuz
        # Strip compound 3sg suffix before attaching 1pl: demiryol + umuz
        base_comp = n[:-1] if not n.endswith(("si", "su", "sü", "sı")) else n[:-2]
        base_lv = last_vowel(base_comp)
        if base_comp and base_comp[-1] in VOWELS:
            poss_1pl = base_comp + "m" + ("ız" if base_lv in "aıâ" else "iz" if base_lv in "eiî" else "uz" if base_lv in "ouû" else "üz")
        else:
            suffix = "ımız" if base_lv in "aıâ" else "imiz" if base_lv in "eiî" else "umuz" if base_lv in "ouû" else "ümüz"
            poss_1pl = base_comp + suffix
    elif low in SYNCOPE_WORDS:
        stem_sync = SYNCOPE_WORDS[low]
        suffix = "ımız" if lv in "aıâ" else "imiz" if lv in "eiî" else "umuz" if lv in "ouû" else "ümüz"
        poss_1pl = stem_sync + suffix
    elif ends_vowel:
        pos_v = "ı" if lv in "aıâ" else "i" if lv in "eiî" else "u" if lv in "ouû" else "ü"
        poss_1pl = n + "m" + pos_v + "z"
    else:
        stem_soft = n
        is_cluster = low.endswith(("rk", "sk", "lk", "tk", "mp", "pt", "kt", "ft"))
        if len(low) > 2 and low not in NON_SOFTENING_MONOSYLLABLES and low not in NON_SOFTENING_LOANWORDS and not is_cluster:
            if low.endswith("p"):
                stem_soft = n[:-1] + ("B" if n[-1].isupper() else "b")
            elif low.endswith("ç"):
                stem_soft = n[:-1] + ("C" if n[-1].isupper() else "c")
            elif low.endswith("t") and low in T_SOFTENING_WORDS:
                stem_soft = n[:-1] + ("D" if n[-1].isupper() else "d")
            elif low.endswith("nk") and low not in ("tank", "pank"):
                stem_soft = n[:-1] + ("G" if n[-1].isupper() else "g")
            elif low.endswith("k"):
                stem_soft = n[:-1] + ("Ğ" if n[-1].isupper() else "ğ")
            elif low.endswith("g") and low.endswith(("log", "gog")):
                stem_soft = n[:-1] + ("Ğ" if n[-1].isupper() else "ğ")
        suffix = "ımız" if lv in "aıâ" else "imiz" if lv in "eiî" else "umuz" if lv in "ouû" else "ümüz"
        poss_1pl = stem_soft + suffix
    forms.append((poss_1pl, "possessive_1pl"))

    return forms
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
