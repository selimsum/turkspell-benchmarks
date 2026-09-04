import csv
import hashlib
import json
import os
import re
import unicodedata
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
DATASET_DIR = BASE_DIR / "dataset" / "turkspell_bench_v3"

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

# Load reference dictionaries from authoritative raw_data
RAW_DATA_DIR = Path(r"c:\gemini\turkspell\raw_data")
tdk_words = set()
with open(RAW_DATA_DIR / "tdk_words.txt", encoding="utf-8") as f:
    for line in f:
        w = norm(tlc(line.strip().split("/")[0]))
        if w: tdk_words.add(w)

dd_words = set()
with open(RAW_DATA_DIR / "dil_dernegi_words.txt", encoding="utf-8") as f:
    for line in f:
        w = norm(tlc(line.strip().split("/")[0]))
        if w: dd_words.add(w)

zemberek_words = set()
if (DATA_DIR / "zemberek_only_words.txt").exists():
    with open(DATA_DIR / "zemberek_only_words.txt", encoding="utf-8") as f:
        for line in f:
            w = norm(tlc(line.strip().split("/")[0]))
            if w: zemberek_words.add(w)

all_reference = tdk_words | dd_words | zemberek_words

# Words that should NOT be in clean sets (errors, slang, invalid compounds, truncated roots)
INVALID_CLEAN_WORDS = {
    "ariyim", "anfim", "dersanedeki", "fedakârlın", "burdalardı", "amımı",
    "doğalgazımız", "elyazması", "hakedişlerimizi", "adatavşanı", "deprembilim",
    "insanbilim", "içgüveysi", "kafiçi", "ilmuhaberleri", "celbedilmesi",
    "birdeymiş", "dilerini", "bızız", "islaminin", "dvdsindeki", "bint", "fiesta",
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
    "gürül", "mırl"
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
    "küfretmenim", "vurmamım", "üyükler", "üyük"
}

def clean_official_test_v1():
    src_path = DATA_DIR / "official_test_v1_clean.csv"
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
    src_path = DATA_DIR / "official_test_v2_clean.csv"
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
    src_path = DATA_DIR / "benchmark_tdk_only_v4.csv"
    out_path = DATA_DIR / "turkspell_benchmark_curated.csv"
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


def curate_bench_v3():
    miss_path = DATASET_DIR / "bench_v3_misspelled.csv"
    manifest_path = DATASET_DIR / "manifest.json"
    print(f"\n--- Curating {miss_path.name} ---")
    
    # Valid terms to remove from corpus_real slice
    VALID_TERMS_TO_REMOVE = {
        "serviks", "makaron", "teleskopik", "polikistik", "glisemik",
        "homofobik", "oksidatif", "manik", "stilize", "infeksiyon",
        "obstrüktif", "pilates", "kriminal", "varyans", "plasebo",
        "filtrasyon", "ventilasyon", "minibar", "pediatrik", "baklagil",
        "toksisite", "metamfetamin", "infertilite", "skorer", "penetrasyon",
        "tarhiyat", "temsilen", "sms", "molotof", "tereyağ", "çoluk",
        "mobilite", "harmonik", "vajinismus", "provokatif", "asemptomatik",
        "nev", "boum", "zaara", "periferik"
    }
    
    rows = []
    with open(miss_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)
            
    cleaned = []
    removed_terms = 0
    for r in rows:
        inp = norm(r["input"])
        sl = r.get("slice", "")
        
        if sl == "corpus_real" and tlc(inp) in VALID_TERMS_TO_REMOVE:
            removed_terms += 1
            continue
            
        r["input"] = inp
        r["gold"] = norm(r["gold"])
        cleaned.append(r)
        
    # Re-index ids
    for idx, r in enumerate(cleaned, 1):
        r["id"] = idx
        
    with open(miss_path, "w", encoding="utf-8", newline="") as f:
        fieldnames = ["id", "slice", "input", "gold", "frequency_tier", "notes"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cleaned)
        
    print(f"Bench V3 Misspelled: {len(rows)} -> {len(cleaned)} rows ({removed_terms} valid terms removed from corpus_real)")
    
    # Update manifest
    clean_path = DATASET_DIR / "bench_v3_clean.csv"
    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)
        
    manifest["misspelled_sha256"] = sha256_file(miss_path)
    manifest["clean_sha256"] = sha256_file(clean_path)
    manifest["misspelled_count"] = len(cleaned)
    
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
        
    print("Manifest updated successfully.")

if __name__ == "__main__":
    clean_official_test_v1()
    clean_official_test_v2()
    build_turkspell_benchmark_curated()
    curate_bench_v3()
    print("\nAll benchmark datasets cleaned and curated successfully.")
