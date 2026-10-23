# -*- coding: utf-8 -*-
"""Deterministic compilation and generation script for Turkspell Benchmark V2.

Builds a larger (25,000 tokens) and cleaner flagship benchmark:
  - 10,000 clean controls (Tier-1 high frequency, Tier-2 morphological inflections, Tier-3 long-tail)
  - 15,000 misspelled test pairs across 7 balanced linguistic slices:
      1. empirical_real (3,500 pairs, 23.3%)
      2. keyboard_levenshtein (3,000 pairs, 20.0%)
      3. diacritic_ascii (2,500 pairs, 16.7%)
      4. phonetic_speech (2,000 pairs, 13.3%)
      5. morphophonological (2,000 pairs, 13.3%)
      6. deep_affix (1,000 pairs, 6.7%)
      7. orthography_circumflex (1,000 pairs, 6.7%)
  - Multi-tier zero-collision sanitization gate:
      * Discards any typo that accidentally forms a valid Turkish word in TDK,
        Dil Derneği, Zemberek stems, homograph index, or reference Hunspell speller.
      * Purges non-Turkish, OCR-corrupted, slang, or invalid clean controls.
  - Dual institutional standard support:
      * TDK Standard (strict official orthography and circumflex rules)
      * Dil Derneği / Dual-Standard (accepts unhatted modern variants as clean)
"""
import csv
import hashlib
import json
import os
import random
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

# Add root directory to sys.path
BASE_DIR = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(BASE_DIR))

from benchmark import config
from benchmark.collision_filter import CollisionFilter
from benchmark.inflections import (
    categorize_frequency,
    inflect_noun,
    inflect_verb,
    load_frequency_dict,
)
from benchmark.lexicons import load_authority_index, tlc
from benchmark.mine_empirical_pairs import EMPIRICAL_CANONICAL_PAIRS
from benchmark.mutations import (
    ORTHOGRAPHY_PAIRS,
    mutate_circumflex,
    mutate_diacritic_ascii,
    mutate_keyboard_levenshtein,
    mutate_morphophonological,
    mutate_phonetic_speech,
)
from benchmark.runner import run_hunspell_l

SEED_V2 = 20260908
OUT_DIR = BASE_DIR / "data" / "active" / "v2"

# Curated non-words, foreign terms, corrupted web crawls, and slang to exclude from clean sets
INVALID_CLEAN_WORDS = {
    "ariyim", "anfim", "dersanedeki", "fedakârlın", "burdalardı", "amımı",
    "doğalgazımız", "elyazması", "hakedişlerimizi", "adatavşanı", "deprembilim",
    "insanbilim", "içgüveysi", "kafiçi", "ilmuhaberleri", "celbedilmesi",
    "birdeymiş", "dilerini", "bızız", "islaminin", "yahudisinin", "dvdsindeki", "bint", "fiesta",
    "dgm", "ıslahev", "kurtbağr", "çamsakız", "yolağz", "sefertas", "hindistanceviz",
    "yurdusev", "hıristiyan", "hıristiyanlarını", "gemicikleri", "bulyonları",
    "yanyanayken", "içiçeydi", "aslolarak", "teşkilatıesasiye", "tuzukuru", "ondokuzu",
    "volatilite", "moron", "moronu", "guava", "termo", "homeopati", "homeopatiyi",
    "kanape", "kanapeye", "ribaund", "ribaundlardaki", "düopol", "estetisyen",
    "çizburger", "hoverkraft", "santrafor", "santraforu", "sinevizyon", "sinevizyondaki",
    "dolarizasyon", "dolarizasyonda", "valililiğin", "aracığıyla", "acımtrak",
    "karanlıklaşıyor", "azab", "takib", "kırlangıc", "sürec", "beyt", "hiss", "kuds",
    "ateşl", "besl", "garantil", "ilgil", "mahke", "zayıfl", "şişmanl", "çalkal",
    "redded", "sırtl", "duraks", "görül", "haritala", "kekel", "mırıl", "mef",
    "sıv", "çakkal", "öho", "las", "kadak", "üstek", "script", "show", "rock",
    "punk", "reset", "oilden", "süpermenden", "meganı", "kentkart", "sarkozy",
    "perslilerin", "doğanay", "hulunun", "ttk", "şovrum", "babamlarda",
    "entelijansiyasını", "sunarı", "uzarın", "menacer", "doğarı", "mamüle",
    "emanetullah", "milliyeye", "ıcığını", "gürül", "mırl", "yada", "elazığ"
}

# Known collision inputs (real Turkish words falsely flagged as typos in older corpora)
EXPLICIT_HOMOGRAPHS = {
    "aciz", "adem", "ademiyet", "adet", "alem", "alimlik", "aliyyülala", "amalık", "amin",
    "araz", "arzuhalci", "arzuhalcilik", "ayan", "aşık", "aşıklık", "batın", "cevizi",
    "ceylanpınar", "dahi", "dahil", "dahiliye", "dahiliyeci", "gülgun", "hak", "hakim",
    "hakimane", "halen", "halet", "haletiruhiye", "halihazır", "halihazırda", "haliyle",
    "hallenmek", "hallice", "halsiz", "halsizce", "halsizleşmek", "halsizlik", "harbi",
    "hemhallik", "hüsnühal", "ilahi", "karlı", "karlılık", "lam", "mahkumane", "mani",
    "melekut", "metin", "milli", "narıbeyza", "nazım", "sadır", "vakıa", "vakıf",
    "varis", "varislik", "varissiz", "yad", "yar", "zahiri", "zati", "zecri", "zifiri",
    "kelime", "kronoloji", "sek", "silahlanma", "vergisi", "i̇çli", "içli",
    "aşıklı", "hayasız", "hayasızca", "karsızca", "yaran", "geleceğinizin",
    "görüntülerinsen", "teknolojilerinsen", "topraklarınsan", "yasamazken",
    "bedeni", "beşeri", "cebri", "cinsi", "dahili", "derhal", "dini", "ebedi", "edebi",
    "ehli", "elifi", "esatiri", "fani", "fenni", "ferdi", "ferdilik", "feri", "fiili",
    "fikri", "halbuki", "hikemi", "ilmi", "ilmihal", "ilmilik", "irsi", "kameri",
    "kavmi", "kesbi", "keyfi", "keyfilik", "laciverdi", "ladini", "nakli", "sari",
    "tahmini", "tarihi", "tatbiki", "tedrici", "temsili", "tenkidi", "zihni", "şekli",
    "şemsi", "şimali", "veri", "sayın", "erik", "türban", "dalan", "ardıl", "arma", "ada",
    "karıma", "bakara", "losyon", "kargolamadı", "nöbetleme", "yok", "yarık",
    "derin", "yem", "sakit", "etli", "nektarin", "aha", "ezme", "cık",
    "keleci", "gözüküş", "günlü", "pur", "dölenme", "pabuçcu", "hadi",
    "şekil", "donanma", "aşılı", "mesut", "ekran", "kavun", "tanjant",
    "kanapeye", "emet", "aka", "kapar", "hidrografi", "kasya", "efir",
    "okunduran", "mesin", "gabak", "mesi", "sahiniz", "tıklarındaki",
    "gelimlinin", "semeliyim", "gustu", "emişsinizdir", "tanabilecekken",
    "ilalarda", "turunun", "oreler", "orecekle", "elmeye", "aysalardır",
    "iyenine", "küfretmenim", "vurmamım", "üyükler", "üyük", "aşıkta",
    "darıda", "tende", "kakışılmak", "sekilsizlik", "suresizlik", "cilli",
    "cinsçik", "evvelcen", "yahudide", "bloğu", "bloğunun", "bloğunda",
    "usulünde", "usulünün", "usulünü", "emrindeki", "kaydıyla",
    "imalatını", "imalatına", "teşkilatı", "teşkilatın", "teşkilatımıza",
    "mescid", "nisbi", "rolündeki", "kar", "hal", "hak", "tabii", "nar",
    # Validated legitimate dictionary words falsely identified as mutation typos
    "akaçlanmak", "akaçlılık", "akidecilik", "apartmacılık", "açındırış", "çisli",
    "iareci", "komazsak", "çarsız", "çenksiz", "nikbinli", "denekçi", "dorucu",
    "sairlik", "derleyicili", "dalayabilme", "elenebilmek", "ekimsizlik",
    "boalık", "marallılık", "massızlık", "nakısçılık", "omcalık", "utanmalık", "çaksız",
    "masalanma", "hulaşınca", "bunuverme", "cesametlenme", "tabalanma",
    "yalanıverme", "akaçlanma", "alpüm", "pekleniş", "peklenme", "pirleşen",
    "poylanma", "pulaşma", "pulaştırabilme", "pulaştırma", "çanlandırılış",
    "dorulanma", "dorusuz", "salamlaştırılmak", "salanabilme", "salanış",
    "ademelmasıda", "ademelmasılar", "ademoğlular", "adetalarda",
    "kanaatımdayım", "kanaattalar",
}

TURKISH_WORD_REGEX = re.compile(r"^[abcçdefgğhıijklmnoöprsştuüvyzâîû]+$", re.IGNORECASE)


def sha256_file(filepath: Path) -> str:
    """Compute SHA-256 over file contents normalized to LF for cross-platform determinism."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        content = f.read()
    h.update(content.replace(b"\r\n", b"\n"))
    return h.hexdigest()


def norm_str(s: str) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFC", s.strip())
    s = s.replace("\u2018", "'").replace("\u2019", "'").replace("`", "'")
    s = s.replace("\u0307", "")  # strip stray combining dot
    return tlc(s)


def is_valid_turkish_word(w: str) -> bool:
    w = norm_str(w)
    if not w or len(w) < 2 or " " in w:
        return False
    if w in INVALID_CLEAN_WORDS or w in EXPLICIT_HOMOGRAPHS:
        return False
    return bool(TURKISH_WORD_REGEX.match(w))


def load_authorities_and_corpus() -> Tuple[Set[str], Set[str], Dict[str, int], Dict[str, dict]]:
    print("[1/5] Loading authority lexicons, corpus frequencies, and circumflex definitions...")
    # Load TDK-only files (first two entries in config.AUTHORITY_FILES: tdk_words.txt & tdk_words_new.txt)
    idx = load_authority_index(config.AUTHORITY_FILES[:2])
    tdk_words = {norm_str(w) for w in idx.get("exact", set()) if is_valid_turkish_word(w)}

    # Dil Derneği words
    dd_words = set()
    dd_path = Path(config.TURKSPELL_REPO) / "raw_data" / "dil_dernegi_words.txt"
    if dd_path.exists():
        with open(dd_path, encoding="utf-8") as f:
            for line in f:
                w = line.strip().split("/")[0].strip()
                if is_valid_turkish_word(w):
                    dd_words.add(norm_str(w))

    # Frequency map
    freq_map = load_frequency_dict(config.OSCAR_FREQUENCIES)

    # Circumflex mappings
    cdata = {}
    circumflex_json = config.REFERENCES_DIR / "tdk_circumflex.json"
    if circumflex_json.exists():
        with open(circumflex_json, encoding="utf-8") as f:
            cdata = json.load(f)

    print(f"  TDK Authority Headwords: {len(tdk_words):,}")
    print(f"  Dil Derneği Words: {len(dd_words):,}")
    print(f"  OSCAR Frequency Entries: {len(freq_map):,}")
    return tdk_words, dd_words, freq_map, cdata


def build_clean_controls(
    tdk_words: Set[str],
    dd_words: Set[str],
    freq_map: Dict[str, int],
    target_count: int = 10000,
    rng: Optional[random.Random] = None,
) -> List[Dict]:
    """Compile 10,000 verified clean control words across 3 stratified frequency tiers."""
    print(f"\n[2/5] Compiling {target_count:,} verified clean controls...")
    if rng is None:
        rng = random.Random(SEED_V2)

    authority_all = tdk_words | dd_words
    clean_dict: Dict[str, Dict] = {}
    ref_dict = str(Path(config.TURKSPELL_REPO) / "tr")

    # 1. Tier 1: High-Frequency Core Vocabulary (Target: 4,000)
    sorted_freq = sorted(
        ((w, freq) for w, freq in freq_map.items() if freq >= 1500),
        key=lambda x: x[1],
        reverse=True,
    )
    for word, freq in sorted_freq:
        nw = norm_str(word)
        if nw in authority_all and is_valid_turkish_word(nw):
            if nw not in clean_dict:
                clean_dict[nw] = {
                    "input": nw,
                    "gold": nw,
                    "slice": "clean_control",
                    "frequency_tier": "tier1_high",
                    "complexity": "stem",
                    "source": "oscar_corpus_authority",
                    "notes": f"freq:{freq}",
                }
                if len(clean_dict) >= 4000:
                    break

    print(f"  Added Tier-1 High-Frequency: {len(clean_dict):,} words")

    # 2. Tier 2: Systematic Morphological Inflections (Target: 3,500)
    tier2_stems = [
        w for w, freq in sorted_freq[len(clean_dict):]
        if w in authority_all and is_valid_turkish_word(w)
    ]
    tier2_count = 0
    target_tier2 = 3500

    # Collect noun inflections
    for stem in tier2_stems:
        if tier2_count >= target_tier2:
            break
        if not stem.endswith("mek") and not stem.endswith("mak") and len(stem) >= 3:
            inflections = inflect_noun(stem)
            for inf_word, complexity in inflections:
                nw = norm_str(inf_word)
                if nw not in clean_dict and is_valid_turkish_word(nw):
                    freq = freq_map.get(nw, freq_map.get(stem, 500))
                    clean_dict[nw] = {
                        "input": nw,
                        "gold": nw,
                        "slice": "clean_control",
                        "frequency_tier": "tier2_mid",
                        "complexity": f"inflected_{complexity}",
                        "source": "morphology_generator",
                        "notes": f"stem:{stem}",
                    }
                    tier2_count += 1
                    if tier2_count >= target_tier2:
                        break

    # Collect verb inflections
    verb_roots = [
        w[:-3] for w in authority_all
        if (w.endswith("mak") or w.endswith("mek")) and len(w) >= 4
    ]
    rng.shuffle(verb_roots)
    for v_root in verb_roots:
        if tier2_count >= target_tier2:
            break
        inflections = inflect_verb(v_root)
        for inf_word, complexity in inflections:
            nw = norm_str(inf_word)
            if nw not in clean_dict and is_valid_turkish_word(nw):
                freq = freq_map.get(nw, 250)
                clean_dict[nw] = {
                    "input": nw,
                    "gold": nw,
                    "slice": "clean_control",
                    "frequency_tier": "tier2_mid",
                    "complexity": f"inflected_{complexity}",
                    "source": "verb_morphology_generator",
                    "notes": f"root:{v_root}",
                }
                tier2_count += 1
                if tier2_count >= target_tier2:
                    break

    print(f"  Added Tier-2 Morphological Inflections: {tier2_count:,} words")

    # 3. Tier 3: Literary, Scientific, and Long-Tail Stems (Target: remaining to 11,000 to buffer speller check)
    v1_clean_path = config.DATASETS.get("v1_clean")
    if v1_clean_path and v1_clean_path.exists():
        with open(v1_clean_path, encoding="utf-8") as f:
            v1_rows = list(csv.DictReader(f))
        for r in v1_rows:
            nw = norm_str(r.get("input", ""))
            if nw in authority_all and is_valid_turkish_word(nw) and nw not in clean_dict:
                tier = r.get("frequency_tier", "tier3_longtail")
                if tier not in {"tier1_high", "tier2_mid", "tier3_longtail"}:
                    tier = "tier3_longtail"
                clean_dict[nw] = {
                    "input": nw,
                    "gold": nw,
                    "slice": "clean_control",
                    "frequency_tier": tier,
                    "complexity": r.get("complexity", "stem"),
                    "source": "v1_curated_clean",
                    "notes": r.get("notes", "verified_authority"),
                }
                if len(clean_dict) >= target_count + 500:
                    break

    # Fill remaining from authority vocabulary
    remaining_authority = sorted(w for w in authority_all if w not in clean_dict and is_valid_turkish_word(w))
    rng.shuffle(remaining_authority)
    for w in remaining_authority:
        if len(clean_dict) >= target_count + 1000:
            break
        freq = freq_map.get(w, 50)
        tier = categorize_frequency(freq)
        clean_dict[w] = {
            "input": w,
            "gold": w,
            "slice": "clean_control",
            "frequency_tier": tier,
            "complexity": "stem",
            "source": "tdk_dd_lexicon",
            "notes": "headword",
        }

    # Audit all clean words with all Turkspell profiles (TDK, DD, Universal)
    print("  -> Verifying clean controls against TDK, DD, and Universal Hunspell spellers...")
    all_clean_words = list(clean_dict.keys())
    ts_dicts = config.get_turkspell_dictionaries()
    unrec_clean = set()
    for d_path in ts_dicts.values():
        unrec_clean |= run_hunspell_l(all_clean_words, d_path)
    valid_clean = [clean_dict[w] for w in all_clean_words if w not in unrec_clean and w in tdk_words]

    print(f"     Clean words recognized by reference speller: {len(valid_clean):,} / {len(all_clean_words):,}")

    clean_list = valid_clean[:target_count]
    clean_list.sort(key=lambda x: x["input"])
    for idx, item in enumerate(clean_list, 1):
        item["id"] = idx

    print(f"  Total Clean Controls compiled: {len(clean_list):,} words")
    return clean_list


def build_misspelled_pairs(
    tdk_words: Set[str],
    dd_words: Set[str],
    freq_map: Dict[str, int],
    cdata: Dict[str, dict],
    target_count: int = 15000,
    rng: Optional[random.Random] = None,
) -> Tuple[List[Dict], List[Dict], List[Dict]]:
    """Compile 15,000 verified misspelled pairs across 7 balanced slices."""
    print(f"\n[3/5] Compiling {target_count:,} misspelled test pairs across 7 linguistic slices...")
    if rng is None:
        rng = random.Random(SEED_V2)

    cf = CollisionFilter()
    authority_all = tdk_words | dd_words
    ref_dict = str(Path(config.TURKSPELL_REPO) / "tr")

    mandatory_circumflex = {
        norm_str(k): norm_str(v)
        for k, v in cdata.get("mandatory_circumflex", {}).items()
    }
    both_accepted = {
        norm_str(k): norm_str(v)
        for k, v in cdata.get("both_accepted", {}).items()
    }
    both_accepted_tokens = set(both_accepted.keys()) | set(both_accepted.values())

    quotas = {
        "empirical_real": 3500,
        "keyboard_levenshtein": 3000,
        "diacritic_ascii": 2500,
        "phonetic_speech": 2000,
        "morphophonological": 2000,
        "deep_affix": 1000,
        "orthography_circumflex": 1000,
    }

    # Track candidates per slice with buffer for speller audit
    candidates_by_slice: Dict[str, Dict[str, Dict]] = {k: {} for k in quotas}
    global_candidate_inputs: Set[str] = set()

    def add_candidate(slice_name: str, inp: str, gold: str, source: str, complexity: str = "stem", notes: str = "") -> bool:
        inp_n = norm_str(inp)
        gold_n = norm_str(gold)
        if not inp_n or not gold_n or inp_n == gold_n:
            return False
        # Single-word spell checkers cannot evaluate compound expressions with spaces correctly
        if " " in inp_n or " " in gold_n:
            return False
        if inp_n in global_candidate_inputs:
            return False

        # Collision checks
        if slice_name == "orthography_circumflex":
            if inp_n in both_accepted_tokens or inp_n in EXPLICIT_HOMOGRAPHS:
                return False
        else:
            if inp_n in authority_all or inp_n in EXPLICIT_HOMOGRAPHS or inp_n in cf.universe:
                return False

        freq = freq_map.get(gold_n, 100)
        tier = categorize_frequency(freq)
        candidates_by_slice[slice_name][inp_n] = {
            "slice": slice_name,
            "input": inp_n,
            "gold": gold_n,
            "frequency_tier": tier,
            "complexity": complexity,
            "source": source,
            "notes": notes,
        }
        global_candidate_inputs.add(inp_n)
        return True

    # 1. Slice: empirical_real (Target: 3,500)
    print("  -> Sourcing empirical_real slice...")
    for gold, inp, note in EMPIRICAL_CANONICAL_PAIRS:
        add_candidate("empirical_real", inp, gold, "canonical_errata", "stem", note)

    v1_miss_path = config.DATASETS.get("v1_misspelled_tdk")
    if v1_miss_path and v1_miss_path.exists():
        with open(v1_miss_path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("slice") == "empirical_real":
                    add_candidate("empirical_real", r["input"], r["gold"], "v1_empirical", r.get("complexity", "stem"), r.get("notes", ""))

    for mkey in ("mukayese_v1_clean", "mukayese_v2_clean"):
        mpath = config.DATASETS.get(mkey)
        if mpath and mpath.exists():
            with open(mpath, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    inp, gold = r.get("input", "").strip(), r.get("gold", "").strip()
                    if inp != gold:
                        add_candidate("empirical_real", inp, gold, f"{mkey}_real", "stem", "academic_corpus")

    print(f"     Candidates empirical_real: {len(candidates_by_slice['empirical_real']):,}")

    # 2. Slice: orthography_circumflex (Target: 1,000)
    print("  -> Sourcing orthography_circumflex slice...")
    
    # 2a. Load authentic dual-standard pairs (where TDK requires circumflex and DD accepts plain form)
    dual_pairs: Dict[str, str] = {}
    gold_tdk_path = config.DATASETS.get("gold_v4_tdk_only")
    gold_dd_path = config.DATASETS.get("gold_v4_tdk_dd")
    if gold_tdk_path and gold_dd_path and gold_tdk_path.exists() and gold_dd_path.exists():
        with open(gold_tdk_path, encoding="utf-8") as f1, open(gold_dd_path, encoding="utf-8") as f2:
            for tr, dr in zip(csv.DictReader(f1), csv.DictReader(f2)):
                inp_t = norm_str(tr.get("input", ""))
                gold_t = norm_str(tr.get("gold", ""))
                gold_d = norm_str(dr.get("gold", ""))
                if inp_t == gold_d and inp_t != gold_t and gold_t:
                    dual_pairs[inp_t] = gold_t

    circ_tdk_path = config.DATASETS.get("circumflex_tdk")
    circ_dd_path = config.DATASETS.get("circumflex_dd")
    if circ_tdk_path and circ_dd_path and circ_tdk_path.exists() and circ_dd_path.exists():
        with open(circ_tdk_path, encoding="utf-8") as f1, open(circ_dd_path, encoding="utf-8") as f2:
            d_c = {norm_str(r["input"]): norm_str(r["gold"]) for r in csv.DictReader(f2)}
            for r in csv.DictReader(f1):
                inp_c = norm_str(r.get("input", ""))
                gold_c = norm_str(r.get("gold", ""))
                if inp_c != gold_c and inp_c in d_c and d_c[inp_c] == inp_c and gold_c:
                    dual_pairs[inp_c] = gold_c

    dd_clean_variant_keys = set(dual_pairs.keys())
    print(f"     Identified {len(dd_clean_variant_keys)} canonical dual-standard circumflex pairs.")

    for plain_inp, hatted_gold in dual_pairs.items():
        add_candidate("orthography_circumflex", plain_inp, hatted_gold, "canonical_dual_standard", "stem", "dual_standard_circumflex")

    # 2b. Mandatory circumflex words where plain form is NOT in TDK
    circ_candidates = sorted(mandatory_circumflex.items())
    rng.shuffle(circ_candidates)
    for plain, hatted in circ_candidates:
        if plain in both_accepted_tokens or plain in EXPLICIT_HOMOGRAPHS:
            continue
        add_candidate("orthography_circumflex", plain, hatted, "tdk_circumflex_authority", "stem", "mandatory_circumflex")

    # 2d. Add inflected forms of circumflex words
    for plain, hatted in circ_candidates:
        if is_valid_turkish_word(hatted) and len(hatted) >= 4:
            for inf_word, complexity in inflect_noun(hatted)[:3]:
                inf_plain = inf_word.replace("â", "a").replace("î", "i").replace("û", "u")
                add_candidate("orthography_circumflex", inf_plain, inf_word, "tdk_circumflex_inflection", complexity, "mandatory_circumflex")

    # 2e. Circumflex benchmark rows
    for ckey in ("circumflex_tdk", "circumflex_dd"):
        c_path = config.DATASETS.get(ckey)
        if c_path and c_path.exists():
            with open(c_path, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    inp, gold = r.get("input", "").strip(), r.get("gold", "").strip()
                    if inp and gold and inp != gold:
                        add_candidate("orthography_circumflex", inp, gold, f"{ckey}_canonical", "stem", "circumflex_suite")

    print(f"     Candidates orthography_circumflex: {len(candidates_by_slice['orthography_circumflex']):,}")

    # 3. Slice: deep_affix (Target: 1,000)
    print("  -> Sourcing deep_affix slice...")
    curated_deep_path = config.DATASETS.get("curated_deep_affix")
    if curated_deep_path and curated_deep_path.exists():
        with open(curated_deep_path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                add_candidate("deep_affix", r["input"], r["gold"], "curated_deep_affix", r.get("complexity", "deep_suffix"), "press_corpus")

    if v1_miss_path and v1_miss_path.exists():
        with open(v1_miss_path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("slice") == "deep_affix":
                    add_candidate("deep_affix", r["input"], r["gold"], "v1_deep_affix", "deep_suffix", r.get("notes", ""))

    print(f"     Candidates deep_affix: {len(candidates_by_slice['deep_affix']):,}")

    # 4. Generator Slices: keyboard_levenshtein, diacritic_ascii, phonetic_speech, morphophonological
    vocab_pool = sorted(w for w in authority_all if is_valid_turkish_word(w) and len(w) >= 4)
    rng.shuffle(vocab_pool)

    # 4a. keyboard_levenshtein (Target: 3,000)
    print("  -> Generating keyboard_levenshtein candidates...")
    target_kb = int(quotas["keyboard_levenshtein"] * 1.3)
    for w in vocab_pool:
        if len(candidates_by_slice["keyboard_levenshtein"]) >= target_kb:
            break
        res = mutate_keyboard_levenshtein(w, rng)
        if res:
            inp, gold, note = res
            add_candidate("keyboard_levenshtein", inp, gold, "keyboard_generator", "stem" if len(w) <= 8 else "inflected", note)

    # 4b. diacritic_ascii (Target: 2,500)
    print("  -> Generating diacritic_ascii candidates...")
    target_diac = int(quotas["diacritic_ascii"] * 1.3)
    diac_words = [w for w in vocab_pool if any(c in w for c in "çğışöü")]
    for w in diac_words:
        if len(candidates_by_slice["diacritic_ascii"]) >= target_diac:
            break
        res = mutate_diacritic_ascii(w, rng)
        if res:
            inp, gold, note = res
            add_candidate("diacritic_ascii", inp, gold, "diacritic_generator", "stem" if len(w) <= 8 else "inflected", note)

    # 4c. phonetic_speech (Target: 2,000)
    print("  -> Generating phonetic_speech candidates...")
    target_phon = int(quotas["phonetic_speech"] * 1.3)
    if v1_miss_path and v1_miss_path.exists():
        with open(v1_miss_path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("slice") == "phonetic_speech":
                    add_candidate("phonetic_speech", r["input"], r["gold"], "v1_phonetic", r.get("complexity", "stem"), r.get("notes", ""))

    for w in vocab_pool:
        if len(candidates_by_slice["phonetic_speech"]) >= target_phon:
            break
        res = mutate_phonetic_speech(w, rng)
        if res:
            inp, gold, note = res
            add_candidate("phonetic_speech", inp, gold, "phonetic_generator", "colloquial_reduction", note)

    # 4d. morphophonological (Target: 2,000)
    print("  -> Generating morphophonological candidates...")
    target_morph = int(quotas["morphophonological"] * 1.3)
    if v1_miss_path and v1_miss_path.exists():
        with open(v1_miss_path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("slice") == "morphophonological":
                    add_candidate("morphophonological", r["input"], r["gold"], "v1_morphophonological", r.get("complexity", "inflected"), r.get("notes", ""))

    for w in vocab_pool:
        if len(candidates_by_slice["morphophonological"]) >= target_morph:
            break
        res = mutate_morphophonological(w, rng)
        if res:
            inp, gold, note = res
            add_candidate("morphophonological", inp, gold, "morph_harmony_generator", "harmony_violation", note)

    # 5. Speller Validation Gate
    print("\n  -> Executing multi-stage speller collision gate...")
    all_candidates: List[Dict] = []
    for s_name, s_map in candidates_by_slice.items():
        all_candidates.extend(s_map.values())

    all_inputs = list({c["input"] for c in all_candidates})
    all_golds = list({c["gold"] for c in all_candidates})

    unrec_inputs = run_hunspell_l(all_inputs, ref_dict)
    unrec_golds = run_hunspell_l(all_golds, ref_dict)
    valid_gold_set = set(all_golds) - unrec_golds | authority_all

    print(f"     Inputs flagged by speller as unrecognized typos: {len(unrec_inputs):,} / {len(all_inputs):,}")
    print(f"     Golds certified as valid words: {len(valid_gold_set):,} / {len(all_golds):,}")

    filtered_by_slice: Dict[str, List[Dict]] = {k: [] for k in quotas}

    for c in all_candidates:
        inp = c["input"]
        gold = c["gold"]
        s_name = c["slice"]

        is_typo = (inp in unrec_inputs) or (" " in inp)
        is_gold_ok = (gold in valid_gold_set)

        if is_typo and is_gold_ok:
            filtered_by_slice[s_name].append(c)

    print("\n  -> Slice counts after speller collision filtering:")
    tdk_final_pairs: List[Dict] = []
    for s_name, quota in quotas.items():
        available = filtered_by_slice[s_name]
        if s_name == "orthography_circumflex":
            dual_cand = [c for c in available if c["input"] in dd_clean_variant_keys]
            other_cand = [c for c in available if c["input"] not in dd_clean_variant_keys]
            rng.shuffle(other_cand)
            selected = (dual_cand + other_cand)[:quota]
        else:
            rng.shuffle(available)
            selected = available[:quota]
        filtered_by_slice[s_name] = selected
        tdk_final_pairs.extend(selected)
        print(f"     - {s_name:25s}: {len(selected):,} / quota {quota:,} (available {len(available):,})")

    # If any slice fell slightly short of quota, backfill to reach exactly 15,000
    if len(tdk_final_pairs) < target_count:
        deficit = target_count - len(tdk_final_pairs)
        print(f"\n  -> Backfilling {deficit:,} pairs to reach exactly {target_count:,}...")
        existing_inputs = {c["input"] for c in tdk_final_pairs}
        pool_backfill = []
        for s_name in ("empirical_real", "keyboard_levenshtein", "diacritic_ascii"):
            for c in candidates_by_slice[s_name].values():
                if c["input"] not in existing_inputs and c["input"] in unrec_inputs and c["gold"] in valid_gold_set:
                    pool_backfill.append(c)
        rng.shuffle(pool_backfill)
        tdk_final_pairs.extend(pool_backfill[:deficit])

    tdk_final_pairs = tdk_final_pairs[:target_count]
    tdk_final_pairs.sort(key=lambda x: (x["slice"], x["input"]))
    for idx, item in enumerate(tdk_final_pairs, 1):
        item["id"] = idx

    # 6. Dil Derneği Standard Derivation
    dd_words_norm = {norm_str(w) for w in dd_words}
    dd_final_pairs: List[Dict] = []
    dd_clean_variants: List[Dict] = []

    for item in tdk_final_pairs:
        inp = item["input"]
        gold = item["gold"]
        sl = item["slice"]

        # Check if Dil Derneği accepts the plain form as clean (excluding mandatory circumflex words like Eflâni)
        is_dd_clean = (
            (sl == "orthography_circumflex") and (
                inp in dd_clean_variant_keys or
                inp in dd_words_norm or
                inp in both_accepted
            )
            and inp not in mandatory_circumflex
        )

        if is_dd_clean:
            dd_clean_variants.append({
                "input": inp,
                "gold": inp,
                "slice": "clean_control",
                "frequency_tier": "dd_accepted_variant",
                "complexity": item.get("complexity", "stem"),
                "source": "dil_dernegi_standard",
                "notes": "unhatted_accepted_circumflex",
            })
        else:
            copied = dict(item)
            if gold in both_accepted:
                copied["gold"] = both_accepted[gold]
            dd_final_pairs.append(copied)

    # Ensure all canonical DD clean variants from V1 are included in DD clean controls
    v1_dd_clean_path = config.DATASETS.get("v1_clean_dd_variants")
    seen_dd_clean = {c["input"] for c in dd_clean_variants}
    if v1_dd_clean_path and v1_dd_clean_path.exists():
        with open(v1_dd_clean_path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                inp = norm_str(r.get("input", ""))
                if inp and inp not in seen_dd_clean:
                    dd_clean_variants.append({
                        "input": inp,
                        "gold": inp,
                        "slice": "clean_control",
                        "frequency_tier": "gold_v4_dd_accepted",
                        "complexity": r.get("complexity", "stem"),
                        "source": "dil_dernegi_standard",
                        "notes": "dd_accepted_circumflex_variant",
                    })
                    seen_dd_clean.add(inp)

    # Ensure no DD clean variant is listed as misspelled in DD dataset
    dd_final_pairs = [item for item in dd_final_pairs if item["input"] not in seen_dd_clean]

    dd_final_pairs.sort(key=lambda x: (x["slice"], x["input"]))
    for idx, item in enumerate(dd_final_pairs, 1):
        item["id"] = idx

    dd_clean_variants.sort(key=lambda x: x["input"])
    for idx, item in enumerate(dd_clean_variants, 1):
        item["id"] = idx

    print(f"\n  Final Compiled Counts:")
    print(f"  - TDK Misspelled: {len(tdk_final_pairs):,} pairs")
    print(f"  - DD Misspelled:  {len(dd_final_pairs):,} pairs")
    print(f"  - DD Clean Variants: {len(dd_clean_variants):,} pairs")

    return tdk_final_pairs, dd_final_pairs, dd_clean_variants


def build_v2():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED_V2)

    tdk_words, dd_words, freq_map, cdata = load_authorities_and_corpus()

    # 1. Clean Controls
    clean_list = build_clean_controls(tdk_words, dd_words, freq_map, target_count=10000, rng=rng)

    # 2. Misspelled Pairs (TDK & DD)
    tdk_miss_list, dd_miss_list, dd_clean_variants = build_misspelled_pairs(
        tdk_words, dd_words, freq_map, cdata, target_count=15000, rng=rng
    )

    # 3. Write Output Files
    print("\n[4/5] Writing Turkspell Benchmark V2 dataset files...")
    clean_csv = OUT_DIR / "bench_v2_clean.csv"
    tdk_miss_csv = OUT_DIR / "bench_v2_misspelled_tdk.csv"
    dd_miss_csv = OUT_DIR / "bench_v2_misspelled_dd.csv"
    dd_clean_csv = OUT_DIR / "bench_v2_clean_dd_variants.csv"

    fieldnames_clean = ["id", "input", "gold", "slice", "frequency_tier", "complexity", "source", "notes"]
    fieldnames_miss = ["id", "slice", "input", "gold", "frequency_tier", "complexity", "source", "notes"]

    with open(clean_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames_clean, lineterminator="\n")
        writer.writeheader()
        writer.writerows(clean_list)

    with open(tdk_miss_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames_miss, lineterminator="\n")
        writer.writeheader()
        writer.writerows(tdk_miss_list)

    with open(dd_miss_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames_miss, lineterminator="\n")
        writer.writeheader()
        writer.writerows(dd_miss_list)

    with open(dd_clean_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames_clean, lineterminator="\n")
        writer.writeheader()
        writer.writerows(dd_clean_variants)

    tdk_slices = Counter(x["slice"] for x in tdk_miss_list)
    dd_slices = Counter(x["slice"] for x in dd_miss_list)

    manifest = {
        "version": "2.0",
        "name": "Turkspell Benchmark V2 (Flagship)",
        "description": "Next-generation flagship Turkish benchmark: 25,000 tokens, zero-collision sanitization, 7 balanced linguistic slices, and dual-standard evaluation",
        "seed": SEED_V2,
        "clean_count": len(clean_list),
        "misspelled_tdk_count": len(tdk_miss_list),
        "misspelled_dd_count": len(dd_miss_list),
        "dd_clean_variants_count": len(dd_clean_variants),
        "tdk_slices": dict(tdk_slices),
        "dd_slices": dict(dd_slices),
        "sha256": {
            "bench_v2_clean.csv": sha256_file(clean_csv),
            "bench_v2_misspelled_tdk.csv": sha256_file(tdk_miss_csv),
            "bench_v2_misspelled_dd.csv": sha256_file(dd_miss_csv),
            "bench_v2_clean_dd_variants.csv": sha256_file(dd_clean_csv),
        }
    }

    manifest_path = OUT_DIR / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print("\n[5/5] Benchmark V2 Compilation Complete!")
    print(f"  Output directory: {OUT_DIR}")
    print(f"  Clean controls: {len(clean_list):,}")
    print(f"  TDK Misspelled: {len(tdk_miss_list):,}")
    print(f"  DD Misspelled:  {len(dd_miss_list):,}")
    print(f"  DD Clean Variants: {len(dd_clean_variants):,}")
    print(f"  TDK Slices: {dict(tdk_slices)}")
    print(f"  DD Slices:  {dict(dd_slices)}")
    print(f"  Manifest written to {manifest_path}")


if __name__ == "__main__":
    build_v2()
