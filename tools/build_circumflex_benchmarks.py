import csv
import json
import os
import random
import sys
import unicodedata
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(BASE_DIR))

from benchmark.config import get_turkspell_repo

DATA_DIR = BASE_DIR / "data" / "active"
FILES_DIR = BASE_DIR / "data" / "references"

random.seed(20260902)

def tlc(s):
    return s.replace("I", "ı").replace("İ", "i").lower()

def norm(s):
    return unicodedata.normalize("NFC", s.strip())

def dehat(s):
    return s.translate(str.maketrans("âîûÂÎÛ", "aiuAIU"))

def build_circumflex_benchmarks():
    print("Building Circumflex Benchmarks (TDK vs Dil Derneği)...")
    
    # 1. Load reference sets from authoritative raw_data
    RAW_DATA_DIR = get_turkspell_repo() / "raw_data"
    tdk_path = RAW_DATA_DIR / "tdk_words.txt"
    dd_path = RAW_DATA_DIR / "dil_dernegi_words.txt"
    json_path = FILES_DIR / "tdk_circumflex.json"

    for req_path in (tdk_path, dd_path):
        if not req_path.exists():
            raise FileNotFoundError(
                f"Authority wordlist not found: {req_path}. "
                "Set TURKSPELL_REPO to a local turkspell checkout containing raw_data/."
            )
    
    tdk_words = set()
    with open(tdk_path, encoding="utf-8") as f:
        for line in f:
            w = norm(line.strip().split('/')[0])
            if w and " " not in w:
                tdk_words.add(w)
                
    dd_words = set()
    with open(dd_path, encoding="utf-8") as f:
        for line in f:
            w = norm(line.strip().split('/')[0])
            if w and " " not in w:
                dd_words.add(w)
                
    tdk_json_map = {}
    if json_path.exists():
        with open(json_path, encoding="utf-8") as f:
            jdata = json.load(f)
            for k, v in jdata.get("mandatory_circumflex", {}).items():
                tdk_json_map[norm(tlc(k))] = norm(tlc(v))
                
    # 2. Identify word groups (strictly excluding homographs where unhatted form is a valid word)
    EXCLUDED_CIRCUMFLEX = {"adedî", "ahdî", "amelî"}
    tdk_a_words = sorted([w for w in tdk_words if ("â" in w or "Â" in w) and dehat(w) not in tdk_words])
    tdk_i_words = sorted([w for w in tdk_words if ("î" in w or "Î" in w) and dehat(w) not in tdk_words and w not in EXCLUDED_CIRCUMFLEX])
    tdk_u_words = sorted([w for w in tdk_words if ("û" in w or "Û" in w) and dehat(w) not in tdk_words])
    
    dd_a_words = sorted([w for w in dd_words if ("â" in w or "Â" in w) and dehat(w) not in dd_words])
    dd_u_words = sorted([w for w in dd_words if ("û" in w or "Û" in w) and dehat(w) not in dd_words])
    
    print(f"TDK words with â: {len(tdk_a_words)}, î: {len(tdk_i_words)}, û: {len(tdk_u_words)} (Homographs excluded)")
    print(f"DD words with â: {len(dd_a_words)}, û: {len(dd_u_words)} (Homographs excluded)")
    
    # =========================================================================
    # BUILD TDK BENCHMARK (Pure Circumflex - Homographs Excluded)
    # =========================================================================
    tdk_records = []
    
    # 2. Nisbet î (TDK mandates î: resmî, askerî, dinî, millî...)
    sample_i = random.sample(tdk_i_words, min(150, len(tdk_i_words)))
    for gold in sample_i:
        inp = dehat(gold)
        tdk_records.append({
            "id": len(tdk_records) + 1,
            "input": inp,
            "gold": gold,
            "type": "misspelled_dehatted",
            "category": "nisbet_i",
            "authority": "TDK"
        })
        tdk_records.append({
            "id": len(tdk_records) + 1,
            "input": gold,
            "gold": gold,
            "type": "clean_control",
            "category": "nisbet_i",
            "authority": "TDK"
        })
        
    # 3. Softening â (kâğıt, rüzgâr, dükkân, tezgâh...)
    sample_a = random.sample(tdk_a_words, min(200, len(tdk_a_words)))
    for gold in sample_a:
        inp = dehat(gold)
        tdk_records.append({
            "id": len(tdk_records) + 1,
            "input": inp,
            "gold": gold,
            "type": "misspelled_dehatted",
            "category": "softening_a",
            "authority": "TDK"
        })
        tdk_records.append({
            "id": len(tdk_records) + 1,
            "input": gold,
            "gold": gold,
            "type": "clean_control",
            "category": "softening_a",
            "authority": "TDK"
        })
        
    # 4. Softening û (sükût, mahkûm, mefkûre...)
    sample_u = random.sample(tdk_u_words, min(30, len(tdk_u_words)))
    for gold in sample_u:
        inp = dehat(gold)
        tdk_records.append({
            "id": len(tdk_records) + 1,
            "input": inp,
            "gold": gold,
            "type": "misspelled_dehatted",
            "category": "softening_u",
            "authority": "TDK"
        })
        tdk_records.append({
            "id": len(tdk_records) + 1,
            "input": gold,
            "gold": gold,
            "type": "clean_control",
            "category": "softening_u",
            "authority": "TDK"
        })
        
    # Write TDK Circumflex Benchmark
    tdk_out_path = DATA_DIR / "circumflex_tdk.csv"
    with open(tdk_out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "input", "gold", "type", "category", "authority"])
        writer.writeheader()
        writer.writerows(tdk_records)
    print(f"Generated {len(tdk_records)} rows for {tdk_out_path.name}")
    
    # =========================================================================
    # BUILD DIL DERNEĞI BENCHMARK (Pure Circumflex - Homographs Excluded)
    # =========================================================================
    dd_records = []
            
    # 2. Nisbet I words: In Dil Derneği, nisbet î is NOT used!
    # Writing 'resmi', 'askeri', 'dini' is the CANONICAL correct form.
    # We test:
    # (a) clean control: input='resmi', gold='resmi' (must be accepted!)
    # (b) if input='resmî', gold='resmi' (correction of obsolete hatted form to DD standard)
    for gold_tdk in sample_i:
        dd_clean = dehat(gold_tdk)
        # Must be in DD dictionary
        if dd_clean in dd_words:
            dd_records.append({
                "id": len(dd_records) + 1,
                "input": dd_clean,
                "gold": dd_clean,
                "type": "clean_control_unhatted",
                "category": "nisbet_i_unhatted",
                "authority": "Dil_Dernegi"
            })
            dd_records.append({
                "id": len(dd_records) + 1,
                "input": gold_tdk, # e.g. resmî
                "gold": dd_clean,  # e.g. resmi
                "type": "misspelled_hatted",
                "category": "nisbet_i_unhatted",
                "authority": "Dil_Dernegi"
            })
            
    # 3. Softening â (kâğıt, rüzgâr, dükkân, tezgâh, âciz... - verified in DD)
    sample_dd_a = [w for w in sample_a if w in dd_words]
    for gold in sample_dd_a:
        inp = dehat(gold)
        dd_records.append({
            "id": len(dd_records) + 1,
            "input": inp,
            "gold": gold,
            "type": "misspelled_dehatted",
            "category": "softening_a",
            "authority": "Dil_Dernegi"
        })
        dd_records.append({
            "id": len(dd_records) + 1,
            "input": gold,
            "gold": gold,
            "type": "clean_control",
            "category": "softening_a",
            "authority": "Dil_Dernegi"
        })
        
    # 4. Softening û in DD (mahkûm, sükût... - verified in DD)
    sample_dd_u = [w for w in sample_u if w in dd_words]
    for gold in sample_dd_u:
        inp = dehat(gold)
        dd_records.append({
            "id": len(dd_records) + 1,
            "input": inp,
            "gold": gold,
            "type": "misspelled_dehatted",
            "category": "softening_u",
            "authority": "Dil_Dernegi"
        })
        dd_records.append({
            "id": len(dd_records) + 1,
            "input": gold,
            "gold": gold,
            "type": "clean_control",
            "category": "softening_u",
            "authority": "Dil_Dernegi"
        })
        
    # Write Dil Derneği Circumflex Benchmark
    dd_out_path = DATA_DIR / "circumflex_dd.csv"
    with open(dd_out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "input", "gold", "type", "category", "authority"])
        writer.writeheader()
        writer.writerows(dd_records)
    print(f"Generated {len(dd_records)} rows for {dd_out_path.name}")

if __name__ == "__main__":
    build_circumflex_benchmarks()
