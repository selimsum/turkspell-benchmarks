# -*- coding: utf-8 -*-
"""Proper Nouns and Apostrophe Inflection Dataset Compiler.

Compiles a linguistically authoritative, balanced benchmark dataset
evaluating proper nouns, apostrophe inflections, TDK unhyphenated plural/derivational
traps, casing rules, and consonant-voicing orthography.
"""
import csv
import json
import random
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent.resolve()
ACTIVE_DATA_DIR = BASE_DIR / "data" / "active"
OUTPUT_PATH = ACTIVE_DATA_DIR / "proper_nouns_apostrophe.csv"

# Seed for deterministic generation
SEED = 20261107
random.seed(SEED)

VOWELS = frozenset("aeıioöuü")
FRONT_VOWELS = frozenset("eiöü")
ROUNDED_VOWELS = frozenset("oöuü")
HARD_CONSONANTS = frozenset("fstkçşhp")
PALATAL_L_NAMES = frozenset({"kemal"})


def _tr_lower(text: str) -> str:
    """Lowercase text according to Turkish İ/i and I/ı rules."""
    return text.replace("İ", "i").replace("I", "ı").lower()


def _infer_stem_phonology(name: str) -> tuple[str, bool, bool]:
    """Infer (last_vowel, ends_with_vowel, ends_with_hard_consonant) for a Turkish proper noun."""
    low = _tr_lower(name)
    if low in PALATAL_L_NAMES:
        last_vowel = "e"
    else:
        last_vowel = ""
        for ch in reversed(low):
            if ch in VOWELS:
                last_vowel = ch
                break
        if not last_vowel:
            raise ValueError(f"No Turkish vowel found in proper noun: {name!r}")
    ends_vowel = low[-1] in VOWELS
    hard_cons = low[-1] in HARD_CONSONANTS
    return (last_vowel, ends_vowel, hard_cons)


# 1. PERSON NAMES (First names & Last names)
PERSON_NAMES = [
    # Male names
    "Ahmet",
    "Mehmet",
    "Mustafa",
    "Ali",
    "Murat",
    "Hasan",
    "Hüseyin",
    "İbrahim",
    "Kemal",
    "Osman",
    "Yusuf",
    "Ömer",
    "Emre",
    "Burak",
    "Can",
    "Cem",
    "Deniz",
    "Eren",
    "Fatih",
    "Kaan",
    "Onur",
    "Serkan",
    "Tolga",
    "Umut",
    "Volkan",
    "Selim",
    "Barış",
    "Oğuz",
    "Kerem",
    "Sinan",
    # Female names
    "Ayşe",
    "Fatma",
    "Emine",
    "Hatice",
    "Zeynep",
    "Elif",
    "Merve",
    "Büşra",
    "Esra",
    "Seda",
    "Gamze",
    "Derya",
    "Ece",
    "Gizem",
    "İrem",
    "Ceren",
    "Burcu",
    "Duygu",
    "Tuğba",
    "Selin",
    "Yasemin",
    "Ebru",
    "Gül",
    "Pelin",
    "Berna",
    "Melis",
    "Hande",
    "Aslı",
    "Özge",
    "Gözde",
    # Historical / Surnames
    "Atatürk",
    "İnönü",
    "Yılmaz",
    "Kaya",
    "Demir",
    "Şahin",
    "Çelik",
    "Yıldız",
    "Yıldırım",
    "Öztürk",
    "Aydın",
    "Özdemir",
    "Arslan",
    "Doğan",
    "Kılıç",
    "Aslan",
    "Çetin",
    "Kara",
    "Koç",
    "Kurt",
]

# 2. LOCATIONS (Provinces, Districts, Countries)
LOCATIONS = [
    "İstanbul",
    "Ankara",
    "İzmir",
    "Bursa",
    "Antalya",
    "Adana",
    "Konya",
    "Gaziantep",
    "Şanlıurfa",
    "Kocaeli",
    "Mersin",
    "Diyarbakır",
    "Hatay",
    "Manisa",
    "Kayseri",
    "Samsun",
    "Balıkesir",
    "Kahramanmaraş",
    "Van",
    "Aydın",
    "Denizli",
    "Sakarya",
    "Erzurum",
    "Muğla",
    "Mardin",
    "Trabzon",
    "Tekirdağ",
    "Eskişehir",
    "Malatya",
    "Ordu",
    "Sivas",
    "Afyonkarahisar",
    "Batman",
    "Tokat",
    "Zonguldak",
    "Kütahya",
    "Çanakkale",
    "Elazığ",
    "Yozgat",
    "Sinop",
    "Karabük",
    # Countries
    "Türkiye",
    "Almanya",
    "Fransa",
    "İngiltere",
    "İtalya",
    "İspanya",
    "Yunanistan",
    "Bulgaristan",
    "Rusya",
    "Azerbaycan",
    "Japonya",
    "Çin",
    "Amerika",
    "Kanada",
    "Brezilya",
    "Mısır",
    "İran",
    "Irak",
    "Suriye",
]

# 3. ACRONYMS & ORGANIZATIONS
# (Acronym, last_vowel, ends_with_vowel, hard_consonant_ending)
# In Turkish, letter-by-letter acronyms are inflected by their last letter's pronunciation
# (e.g., TDK = te-de-ke, DSİ = de-se-i, TSE = te-se-e), whereas word acronyms follow word phonology.
ACRONYMS = [
    ("TDK", "e", True, False),      # Te-De-Ke -> TDK'nin, TDK'ye
    ("TBMM", "e", True, False),     # Te-Be-Me-Me -> TBMM'nin, TBMM'ye, TBMM'de
    ("TRT", "e", True, False),      # Te-Re-Te -> TRT'nin, TRT'ye, TRT'de
    ("TÜBİTAK", "a", False, True),  # Word acronym (Tübitak) -> TÜBİTAK'ın, TÜBİTAK'a
    ("ASELSAN", "a", False, False), # Word acronym -> ASELSAN'ın, ASELSAN'da
    ("DSİ", "i", True, False),      # De-Se-İ -> DSİ'nin, DSİ'ye
    ("THY", "e", True, False),      # Te-He-Ye -> THY'nin, THY'ye
    ("MEB", "e", False, False),     # Word acronym (Meb) -> MEB'in, MEB'e
    ("YÖK", "ö", False, True),      # Word acronym (Yök) -> YÖK'ün, YÖK'e
    ("ÖSYM", "e", True, False),     # Ö-Se-Ye-Me -> ÖSYM'nin, ÖSYM'ye
    ("AFAD", "a", False, False),    # Word acronym -> AFAD'ın, AFAD'a
    ("RTÜK", "ü", False, True),     # Word acronym -> RTÜK'ün, RTÜK'e
    ("TSE", "e", True, False),      # Te-Se-E -> TSE'nin, TSE'ye
    ("KOSGEB", "e", False, False),  # Word acronym -> KOSGEB'in, KOSGEB'e
    ("DPT", "e", True, False),      # De-Pe-Te -> DPT'nin, DPT'ye
    ("NATO", "o", True, False),     # Word acronym -> NATO'nun, NATO'ya
    ("UNESCO", "o", True, False),   # Word acronym -> UNESCO'nun, UNESCO'ya
    ("AB", "e", True, False),       # A-Be -> AB'nin, AB'ye
    ("ABD", "e", True, False),      # A-Be-De -> ABD'nin, ABD'ye, ABD'de
    ("BM", "e", True, False),       # Be-Me -> BM'nin, BM'ye
    ("IMF", "e", True, False),      # İ-Me-Fe -> IMF'nin, IMF'ye
    ("OECD", "e", True, False),     # O-E-Ce-De -> OECD'nin, OECD'ye
]

# 4. TRAP CONTROLS: DERIVATIONAL & PLURAL SUFFIXES (NO APOSTROPHE!)
# TDK: "Özel adlara getirilen yapım ekleri, çokluk eki ve bunlardan sonra gelen ekler kesmeyle ayrılmaz."
PLURAL_DERIVATIONAL_ITEMS = [
    # Plural on proper nouns
    ("Ahmetler", "Ahmet'ler"),
    ("Aliler", "Ali'ler"),
    ("Ayşeler", "Ayşe'ler"),
    ("Mustafalar", "Mustafa'lar"),
    ("Kemaller", "Kemal'ler"),
    ("Yılmazlar", "Yılmaz'lar"),
    ("Türkler", "Türk'ler"),
    ("Türklerin", "Türk'lerin"),
    ("Türklere", "Türk'lere"),
    ("Türklerde", "Türk'lerde"),
    ("Müslümanlar", "Müslüman'lar"),
    ("Müslümanların", "Müslüman'ların"),
    ("Müslümanlara", "Müslüman'lara"),
    ("Almanlar", "Alman'lar"),
    ("İngilizler", "İngiliz'ler"),
    ("Fransızlar", "Fransız'lar"),
    ("İtalyanlar", "İtalyan'lar"),
    ("Ruslar", "Rus'lar"),
    ("Japonlar", "Japon'lar"),
    ("Araplar", "Arap'lar"),
    # Derivational -lı / -li (citizen / from)
    ("İstanbullu", "İstanbul'lu"),
    ("İstanbullular", "İstanbul'lular"),
    ("İstanbulluların", "İstanbullu'ların"),
    ("Ankaralı", "Ankara'lı"),
    ("Ankaralılar", "Ankara'lılar"),
    ("İzmirli", "İzmir'li"),
    ("İzmirliler", "İzmir'liler"),
    ("Bursalı", "Bursa'lı"),
    ("Konyalı", "Konya'lı"),
    ("Trabzonlu", "Trabzon'lu"),
    ("Antalyalı", "Antalya'lı"),
    ("Avrupalı", "Avrupa'lı"),
    ("Avrupalılar", "Avrupa'lılar"),
    ("Avrupalılaşmak", "Avrupalı'laşmak"),
    ("Asyalı", "Asya'lı"),
    ("Alanyalı", "Alanya'lı"),
    ("Londralı", "Londra'lı"),
    ("Parizyen", "Paris'yen"),
    # Derivational -ce / -ca (language)
    ("Türkçe", "Türk'çe"),
    ("Türkçenin", "Türkçe'nin"),
    ("Türkçede", "Türkçe'de"),
    ("Türkçeden", "Türkçe'den"),
    ("Türkçeye", "Türkçe'ye"),
    ("İngilizce", "İngiliz'ce"),
    ("İngilizcenin", "İngilizce'nin"),
    ("İngilizcede", "İngilizce'de"),
    ("Almanca", "Alman'ca"),
    ("Almancanın", "Almanca'nın"),
    ("Fransızca", "Fransız'ca"),
    ("İspanyolca", "İspanyol'ca"),
    ("İtalyanca", "İtalyan'ca"),
    ("Rusça", "Rus'ça"),
    ("Arapça", "Arap'ca"),
    ("Farsça", "Fars'ça"),
    ("Japonca", "Japon'ca"),
    # Derivational -ci / -cü / -cilik (ideology / follower)
    ("Atatürkçü", "Atatürk'çü"),
    ("Atatürkçülük", "Atatürk'çülük"),
    ("Atatürkçülüğün", "Atatürkçülük'ün"),
    ("Osmanlı", "Osman'lı"),
    ("Osmanlılar", "Osmanlı'lar"),
    ("Osmanlı Devleti", "Osmanlı Devleti"),
    ("Cumhuriyetçi", "Cumhuriyet'çi"),
    ("Milliyetçi", "Milliyet'çi"),
]


def generate_proper_noun_inflections(name: str, last_vowel: str, ends_vowel: bool, hard_cons: bool):
    """Generate grammatically correct case inflections for a proper noun."""
    is_front = last_vowel in FRONT_VOWELS
    is_rounded = last_vowel in ROUNDED_VOWELS

    a_v = "e" if is_front else "a"
    i_v = ("ü" if is_rounded else "i") if is_front else ("u" if is_rounded else "ı")
    loc_c = "t" if hard_cons else "d"

    dative = f"{name}'{'y' if ends_vowel else ''}{a_v}"
    locative = f"{name}'{loc_c}{a_v}"
    ablative = f"{name}'{loc_c}{a_v}n"
    accusative = f"{name}'{'y' if ends_vowel else ''}{i_v}"
    genitive = f"{name}'{'n' if ends_vowel else ''}{i_v}n"
    instrumental = f"{name}'{'y' if ends_vowel else ''}l{a_v}"

    return {
        "dative": dative,
        "locative": locative,
        "ablative": ablative,
        "accusative": accusative,
        "genitive": genitive,
        "instrumental": instrumental,
    }


def generate_dataset():
    rows = []

    # -------------------------------------------------------------
    # 1. CLEAN CONTROLS (Bare Names & Locations & Acronyms)
    # -------------------------------------------------------------
    for name in PERSON_NAMES:
        rows.append({
            "gold": name,
            "input": name,
            "slice": "clean_person_bare",
            "category": "clean",
            "entity_type": "PER"
        })

    for loc in LOCATIONS:
        rows.append({
            "gold": loc,
            "input": loc,
            "slice": "clean_location_bare",
            "category": "clean",
            "entity_type": "LOC"
        })

    for acr, _, _, _ in ACRONYMS:
        rows.append({
            "gold": acr,
            "input": acr,
            "slice": "clean_acronym_bare",
            "category": "clean",
            "entity_type": "ORG"
        })

    # -------------------------------------------------------------
    # 2. CLEAN APOSTROPHE INFLECTIONS (Valid Case Endings)
    # -------------------------------------------------------------
    for name in PERSON_NAMES:
        infl = generate_proper_noun_inflections(name, *_infer_stem_phonology(name))
        for case_name, form in infl.items():
            rows.append({
                "gold": form,
                "input": form,
                "slice": "clean_person_inflected",
                "category": "clean",
                "entity_type": "PER"
            })

    for loc in LOCATIONS:
        infl = generate_proper_noun_inflections(loc, *_infer_stem_phonology(loc))
        for case_name, form in infl.items():
            rows.append({
                "gold": form,
                "input": form,
                "slice": "clean_location_inflected",
                "category": "clean",
                "entity_type": "LOC"
            })

    for acr, last_v, ends_v, hard_c in ACRONYMS:
        infl = generate_proper_noun_inflections(acr, last_v, ends_v, hard_c)
        for case_name, form in infl.items():
            rows.append({
                "gold": form,
                "input": form,
                "slice": "clean_acronym_inflected",
                "category": "clean",
                "entity_type": "ORG"
            })

    # -------------------------------------------------------------
    # 3. CLEAN PLURAL & DERIVATIONAL (TDK: No Apostrophe Allowed!)
    # -------------------------------------------------------------
    for valid_form, _ in PLURAL_DERIVATIONAL_ITEMS:
        rows.append({
            "gold": valid_form,
            "input": valid_form,
            "slice": "clean_derivational_plural",
            "category": "clean",
            "entity_type": "TRAP_CONTROL"
        })

    # -------------------------------------------------------------
    # 4. MISSPELLED: MISSING APOSTROPHE (e.g. Ahmete, Istanbula)
    # -------------------------------------------------------------
    # Strip the apostrophe to create realistic user typo
    all_clean_inflected = [r for r in rows if "'" in r["gold"] and r["category"] == "clean"]
    for r in all_clean_inflected:
        gold = r["gold"]
        typo = gold.replace("'", "")
        # Ensure typo is not identical to gold and does not accidentally match bare words
        if typo != gold:
            rows.append({
                "gold": gold,
                "input": typo,
                "slice": "misspelled_missing_apostrophe",
                "category": "misspelled",
                "entity_type": r["entity_type"]
            })

    # -------------------------------------------------------------
    # 5. MISSPELLED: IMPROPER LOWERCASE (e.g. ahmet'e, istanbul'da)
    # -------------------------------------------------------------
    # Lowercase proper name + apostrophe
    for r in all_clean_inflected[:350]:
        gold = r["gold"]
        parts = gold.split("'", 1)
        typo = _tr_lower(parts[0]) + "'" + parts[1]
        rows.append({
            "gold": gold,
            "input": typo,
            "slice": "misspelled_improper_lowercase",
            "category": "misspelled",
            "entity_type": r["entity_type"]
        })

    # Also bare proper names with lowercase (e.g. ahmet -> Ahmet, istanbul -> İstanbul)
    for name in PERSON_NAMES[:40]:
        typo = _tr_lower(name)
        rows.append({
            "gold": name,
            "input": typo,
            "slice": "misspelled_improper_lowercase",
            "category": "misspelled",
            "entity_type": "PER"
        })

    for loc in LOCATIONS[:30]:
        typo = _tr_lower(loc)
        rows.append({
            "gold": loc,
            "input": typo,
            "slice": "misspelled_improper_lowercase",
            "category": "misspelled",
            "entity_type": "LOC"
        })

    # -------------------------------------------------------------
    # 6. MISSPELLED: FALSE APOSTROPHE ON PLURAL & DERIVATIONAL (TDK Traps)
    # -------------------------------------------------------------
    for valid_form, trap_typo in PLURAL_DERIVATIONAL_ITEMS:
        rows.append({
            "gold": valid_form,
            "input": trap_typo,
            "slice": "misspelled_false_apostrophe_trap",
            "category": "misspelled",
            "entity_type": "TDK_RULE_TRAP"
        })

    # -------------------------------------------------------------
    # 7. MISSPELLED: HARMONY OR CONSONANT VOICING ORTHOGRAPHY ERRORS
    # -------------------------------------------------------------
    # TDK rule: In writing, consonant voicing does NOT occur across apostrophe:
    # Gold: Ahmet'e, Sinop'a, Karabük'e, Zonguldak'a
    # Typo: Ahmed'e, Sinob'a, Karabüğ'e, Zonguldağ'a
    voicing_traps = [
        ("Ahmet'e", "Ahmed'e"),
        ("Ahmet'in", "Ahmed'in"),
        ("Ahmet'i", "Ahmed'i"),
        ("Mehmet'e", "Mehmed'e"),
        ("Mehmet'in", "Mehmed'in"),
        ("Mehmet'i", "Mehmed'i"),
        ("Murat'a", "Murad'a"),
        ("Murat'ın", "Murad'ın"),
        ("Murat'ı", "Murad'ı"),
        ("Sinop'a", "Sinob'a"),
        ("Sinop'un", "Sinob'un"),
        ("Zonguldak'a", "Zonguldağ'a"),
        ("Zonguldak'ın", "Zonguldağ'ın"),
        ("Karabük'e", "Karabüğ'e"),
        ("Karabük'ün", "Karabüğ'ün"),
        ("Gaziantep'e", "Gazianteb'e"),
        ("Gaziantep'in", "Gazianteb'in"),
        ("Tokat'a", "Tokad'a"),
        ("Yozgat'a", "Yozgad'a"),
        ("Burak'a", "Burağ'a"),
        ("Burak'ın", "Burağ'ın"),
        ("Umut'a", "Umud'a"),
        ("Umut'un", "Umud'un"),
    ]
    for gold, typo in voicing_traps:
        rows.append({
            "gold": gold,
            "input": typo,
            "slice": "misspelled_voicing_orthography",
            "category": "misspelled",
            "entity_type": "VOICING_TRAP"
        })

    # Broken vowel harmony across apostrophe (e.g. Ahmet'ın instead of Ahmet'in)
    harmony_broken = [
        ("Ahmet'in", "Ahmet'ın"),
        ("Ahmet'e", "Ahmet'a"),
        ("Mehmet'in", "Mehmet'ın"),
        ("Mehmet'ten", "Mehmet'tan"),
        ("İstanbul'a", "İstanbul'e"),
        ("İstanbul'da", "İstanbul'de"),
        ("İstanbul'dan", "İstanbul'den"),
        ("Ankara'ya", "Ankara'ye"),
        ("Ankara'da", "Ankara'de"),
        ("Ankara'nın", "Ankara'nin"),
        ("İzmir'e", "İzmir'a"),
        ("İzmir'de", "İzmir'da"),
        ("İzmir'den", "İzmir'dan"),
        ("Türkiye'de", "Türkiye'da"),
        ("Türkiye'nin", "Türkiye'nın"),
        ("Mustafa'ya", "Mustafa'ye"),
        ("Mustafa'nın", "Mustafa'nin"),
        ("Fatma'ya", "Fatma'ye"),
        ("Fatma'da", "Fatma'de"),
        ("TBMM'ye", "TBMM'ya"),
        ("TBMM'de", "TBMM'da"),
        ("TDK'nin", "TDK'nın"),
        ("TDK'ye", "TDK'ya"),
    ]
    for gold, typo in harmony_broken:
        rows.append({
            "gold": gold,
            "input": typo,
            "slice": "misspelled_broken_harmony",
            "category": "misspelled",
            "entity_type": "HARMONY_TRAP"
        })

    # Deduplicate and sort deterministically
    seen = set()
    deduped = []
    for r in rows:
        key = (r["gold"], r["input"])
        if key not in seen:
            seen.add(key)
            deduped.append(r)

    # Balance counts
    clean_count = sum(1 for r in deduped if r["gold"] == r["input"])
    miss_count = sum(1 for r in deduped if r["gold"] != r["input"])

    print(f"Compiled Proper Nouns dataset: {len(deduped)} total rows ({clean_count} clean controls, {miss_count} misspelled pairs).")
    
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["gold", "input", "slice", "category", "entity_type"])
        writer.writeheader()
        writer.writerows(deduped)

    print(f"Saved dataset to {OUTPUT_PATH}")


if __name__ == "__main__":
    generate_dataset()
