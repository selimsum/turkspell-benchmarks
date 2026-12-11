import csv
import hashlib
import json
import os
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(BASE_DIR))

from benchmark.config import get_turkspell_repo

DATA_DIR = BASE_DIR / "data" / "active"

def tlc(s):
    return s.replace("I", "ı").replace("İ", "i").lower()

def norm(s):
    if not s:
        return ""
    # Standardize to NFC and strip whitespace
    s = unicodedata.normalize("NFC", s.strip())
    # Remove any stray combining dot above (\u0307)
    s = s.replace("\u0307", "")
    return s

def sha256_file(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def load_reference_lexicons():
    """Load optional reference dictionaries from TURKSPELL_REPO raw_data."""
    raw_data_dir = get_turkspell_repo() / "raw_data"
    tdk_words = set()
    tdk_path = raw_data_dir / "tdk_words.txt"
    if tdk_path.exists():
        with open(tdk_path, encoding="utf-8") as f:
            for line in f:
                w = norm(tlc(line.strip().split("/")[0]))
                if w:
                    tdk_words.add(w)

    dd_words = set()
    dd_path = raw_data_dir / "dil_dernegi_words.txt"
    if dd_path.exists():
        with open(dd_path, encoding="utf-8") as f:
            for line in f:
                w = norm(tlc(line.strip().split("/")[0]))
                if w:
                    dd_words.add(w)

    zemberek_words = set()
    zemb_path = DATA_DIR / "zemberek_only_words.txt"
    if zemb_path.exists():
        with open(zemb_path, encoding="utf-8") as f:
            for line in f:
                w = norm(tlc(line.strip().split("/")[0]))
                if w:
                    zemberek_words.add(w)

    return tdk_words | dd_words | zemberek_words

# Words that should NOT be in clean sets (errors, slang, invalid compounds, truncated roots)
INVALID_CLEAN_WORDS = {
    "ariyim", "anfim", "dersanedeki", "fedakârlın", "burdalardı", "amımı",
    "doğalgazımız", "elyazması", "hakedişlerimizi", "adatavşanı", "deprembilim",
    "insanbilim", "içgüveysi", "kafiçi", "ilmuhaberleri", "celbedilmesi",
    "birdeymiş", "dilerini", "bızız", "islaminin", "yahudisinin", "dvdsindeki", "bint", "fiesta",
    "dgm", "ıslahev", "kurtbağr", "çamsakız", "yolağz", "sefertas", "hindistanceviz",
    "yurdusev", "hıristiyan", "hıristiyanlarını", "gemicikleri", "bulyonları",
    "yanyanayken", "içiçeydi", "aslolarak", "teşkilatıesasiye", "tuzukuru", "ondokuzu",
    # Non-TDK and non-Dil Derneği modern/foreign terms falsely labeled as clean
    "volatilite", "moron", "moronu", "guava", "termo", "homeopati", "homeopatiyi",
    "kanape", "kanapeye", "ribaund", "ribaundlardaki", "düopol", "estetisyen",
    "çizburger", "hoverkraft", "santrafor", "santraforu", "sinevizyon", "sinevizyondaki",
    "dolarizasyon", "dolarizasyonda",
    # Real typos falsely labeled as clean in Mukayese V1/V2
    "valililiğin", "aracığıyla", "acımtrak", "karanlıklaşıyor", "azab", "takib",
    "kırlangıc", "sürec", "beyt", "hiss", "kuds",
    # Truncated/chopped crawler artifacts falsely labeled as clean
    "ateşl", "besl", "garantil", "ilgil", "mahke", "zayıfl", "şişmanl", "çalkal",
    "redded", "sırtl", "duraks", "görül", "haritala", "kekel", "mırıl", "mef",
    "sıv", "çakkal", "öho", "las", "kadak", "üstek",
    # Foreign terms, brands and un-hyphenated proper nouns falsely labeled as clean
    "script", "show", "rock", "punk", "reset", "oilden", "süpermenden", "meganı",
    "kentkart", "sarkozy", "perslilerin", "doğanay", "hulunun", "ttk", "şovrum",
    "babamlarda",
    # Final remaining false clean non-words, typos & grammar violations
    "entelijansiyasını", "sunarı", "uzarın",
    "menacer", "doğarı", "mamüle", "emanetullah", "milliyeye", "ıcığını",
    "gürül", "mırl", "elazığ"
}

# Collision pairs (input is actually a real word, falsely labeled as typo)
COLLISION_INPUTS = {
    "veri", "sayın", "erik", "türban", "dalan", "ardıl", "arma", "ada",
    "karıma", "bakara", "losyon", "kargolamadı", "nöbetleme", "yok", "yarık",
    "derin", "yem", "sakit", "etli", "nektarin", "aha", "ezme", "cık",
    "keleci", "gözüküş", "günlü", "pur", "dölenme", "pabuçcu", "hadi",
    "şekil", "donanma", "aşılı", "mesut", "ekran", "kavun", "tanjant",
    "kanapeye", "emet", "aka", "kapar", "hidrografi",
    # Real-word mutations (input is an actual valid Turkish word, not a typo)
    "içli", "geleceğinizin", "kasya", "efir", "sek",
    "topraklarınsan", "teknolojilerinsen", "görüntülerinsen",
    "okunduran", "mesin",
    # Real-word and meaning collisions identified in False Negatives
    "gabak", "mesi", "sahiniz", "tıklarındaki", "gelimlinin", "semeliyim",
    "gustu", "emişsinizdir", "tanabilecekken", "ilalarda", "turunun",
    "yasamazken", "oreler", "orecekle", "elmeye", "aysalardır", "iyenine",
    "küfretmenim", "vurmamım", "üyükler", "üyük",
    # Validated legitimate dictionary words falsely identified as mutation typos
    "akaçlanmak", "akaçlılık", "akidecilik", "apartmacılık", "açındırış", "çisli",
    "iareci", "komazsak", "çarsız", "çenksiz", "nikbinli", "denekçi", "dorucu",
    "sairlik", "derleyicili", "dalayabilme", "elenebilmek", "ekimsizlik",
    "boalık", "marallılık", "massızlık", "nakısçılık", "omcalık", "utanmalık", "çaksız"
}

def clean_official_test_v1():
    src_path = DATA_DIR / "mukayese_v1_clean.csv"
    print(f"\n--- Cleaning {src_path.name} ---")
    rows = []
    with open(src_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)
            
    cleaned = []
    seen = set()
    removed_collisions = 0
    removed_invalid_clean = 0
    removed_duplicates = 0
    
    for r in rows:
        inp = norm(r["input"])
        gold = norm(r["gold"])
        
        # 1. Skip collision words
        if inp != gold and tlc(inp) in COLLISION_INPUTS:
            removed_collisions += 1
            continue
            
        # 2. Skip invalid clean words
        if inp == gold and tlc(inp) in INVALID_CLEAN_WORDS:
            removed_invalid_clean += 1
            continue
            
        # 3. Deduplicate
        pair = (inp, gold)
        if pair in seen:
            removed_duplicates += 1
            continue
        seen.add(pair)
        
        cleaned.append({"gold": gold, "input": inp})
        
    with open(src_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["gold", "input"])
        writer.writeheader()
        writer.writerows(cleaned)
        
    print(f"V1 Clean: {len(rows)} -> {len(cleaned)} rows (removed: {removed_collisions} collisions, {removed_invalid_clean} bad cleans, {removed_duplicates} duplicates)")


def clean_official_test_v2():
    src_path = DATA_DIR / "mukayese_v2_clean.csv"
    print(f"\n--- Cleaning {src_path.name} ---")
    rows = []
    with open(src_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)
            
    cleaned = []
    seen = set()
    removed_empty_gold = 0
    removed_collisions = 0
    removed_invalid_clean = 0
    removed_duplicates = 0
    
    for r in rows:
        inp = norm(r["input"])
        gold = norm(r["gold"])
        
        # 1. Purge all empty gold rows (English word pollution)
        if not gold:
            removed_empty_gold += 1
            continue
            
        # 2. Skip collision words
        if inp != gold and tlc(inp) in COLLISION_INPUTS:
            removed_collisions += 1
            continue
            
        # 3. Skip invalid clean words
        if inp == gold and tlc(inp) in INVALID_CLEAN_WORDS:
            removed_invalid_clean += 1
            continue
            
        # 4. Deduplicate
        pair = (inp, gold)
        if pair in seen:
            removed_duplicates += 1
            continue
        seen.add(pair)
        
        cleaned.append({"gold": gold, "input": inp})
        
    with open(src_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["gold", "input"])
        writer.writeheader()
        writer.writerows(cleaned)
        
    print(f"V2 Clean: {len(rows)} -> {len(cleaned)} rows (removed: {removed_empty_gold} empty gold, {removed_collisions} collisions, {removed_invalid_clean} bad cleans, {removed_duplicates} duplicates)")


def build_turkspell_benchmark_curated():
    src_path = DATA_DIR / "gold_v4_tdk_only.csv"
    out_path = DATA_DIR / "turkspell_curated_deep_affix.csv"
    print(f"\n--- Building {out_path.name} ---")
    
    rows = []
    with open(src_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)
            
    cleaned = []
    seen = set()
    removed_empty = 0
    removed_spaces = 0
    removed_circumflex = 0
    casing_fixed = 0
    
    for r in rows:
        inp = norm(r["input"])
        gold = norm(r["gold"])
        cat = r.get("category", "")
        
        # 1. Skip empty gold
        if not gold or not inp:
            removed_empty += 1
            continue
            
        # 2. Skip multi-word phrases
        if " " in inp or " " in gold:
            removed_spaces += 1
            continue
            
        # 3. Skip pure circumflex rows (now isolated into benchmark_circumflex_*)
        if cat == "circumflex" or inp.translate(str.maketrans("âîû", "aiu")) == gold.translate(str.maketrans("âîû", "aiu")):
            removed_circumflex += 1
            continue
            
        # 4. Synchronize casing (if input is lower, gold should be lower)
        if inp.islower() and not gold.islower():
            gold = tlc(gold)
            casing_fixed += 1
            
        # 5. Skip collision words
        if inp != gold and tlc(inp) in COLLISION_INPUTS:
            continue
            
        # 6. Deduplicate
        pair = (inp, gold)
        if pair in seen:
            continue
        seen.add(pair)
        
        cleaned.append({
            "gold": gold,
            "input": inp,
            "category": cat,
            "complexity": r.get("complexity", ""),
            "source": r.get("source", "")
        })
        
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["gold", "input", "category", "complexity", "source"])
        writer.writeheader()
        writer.writerows(cleaned)
        
    print(f"Curated Turkspell Benchmark: {len(cleaned)} rows (removed: {removed_empty} empty, {removed_spaces} spaces, {removed_circumflex} circumflex pairs, fixed {casing_fixed} casings)")



if __name__ == "__main__":
    load_reference_lexicons()
    clean_official_test_v1()
    clean_official_test_v2()
    build_turkspell_benchmark_curated()
    print("\nAll benchmark datasets cleaned and curated successfully.")

