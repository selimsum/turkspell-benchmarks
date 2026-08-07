import csv
import random
import re
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
TDK_FILE = DATA_DIR / "TDK_turkce_kelime_listesi.txt"
MAGAZINE_FILE = DATA_DIR / "magazine_corpus.txt"
OUTPUT_FILE = DATA_DIR / "turkspell_benchmark_v1.csv"

random.seed(42)

TURKISH_ASCII_MAP = str.maketrans({
    'ç': 'c', 'Ç': 'C',
    'ğ': 'g', 'Ğ': 'G',
    'ı': 'i', 'I': 'I', 'İ': 'I',
    'ö': 'o', 'Ö': 'O',
    'ş': 's', 'Ş': 'S',
    'ü': 'u', 'Ü': 'U',
    'â': 'a', 'Â': 'A',
    'î': 'i', 'Î': 'I',
    'û': 'u', 'Û': 'U'
})

Q_KEYBOARD_ADJACENT = {
    'a': ['s', 'q', 'z', 'w'],
    'b': ['v', 'g', 'h', 'n'],
    'c': ['x', 'd', 'v'],
    'ç': ['ö', 'l', 'i'],
    'd': ['s', 'e', 'r', 'f', 'c', 'x'],
    'e': ['w', '3', '4', 'r', 'd', 's'],
    'f': ['d', 'r', 't', 'g', 'v', 'c'],
    'g': ['f', 't', 'y', 'h', 'b', 'v'],
    'ğ': ['p', 'ü', 'i'],
    'h': ['g', 'y', 'u', 'j', 'n', 'b'],
    'ı': ['u', 'i', 'o', 'k'],
    'i': ['k', 'o', 'p', 'ş', 'ğ'],
    'j': ['h', 'u', 'i', 'k', 'm', 'n'],
    'k': ['j', 'i', 'o', 'l', 'm'],
    'l': ['k', 'o', 'p', 'ş'],
    'm': ['n', 'j', 'k'],
    'n': ['b', 'h', 'j', 'm'],
    'o': ['i', '9', '0', 'p', 'l', 'k'],
    'ö': ['l', 'ş', 'ç'],
    'p': ['o', '0', 'ğ', 'l'],
    'r': ['e', '4', '5', 't', 'f', 'd'],
    's': ['a', 'w', 'e', 'd', 'x', 'z'],
    'ş': ['l', 'ö', 'ç', 'i'],
    't': ['r', '5', '6', 'y', 'g', 'f'],
    'u': ['y', '7', '8', 'ı', 'h', 'j'],
    'ü': ['ğ', 'p', 'i'],
    'v': ['c', 'f', 'g', 'b'],
    'y': ['t', '6', '7', 'u', 'h', 'g'],
    'z': ['a', 's', 'x']
}

def generate_keyboard_typo(word):
    if len(word) <= 3:
        return word
    chars = list(word.lower())
    idx_candidates = [i for i, c in enumerate(chars) if c in Q_KEYBOARD_ADJACENT]
    if not idx_candidates:
        return word
    idx = random.choice(idx_candidates)
    replacement = random.choice(Q_KEYBOARD_ADJACENT[chars[idx]])
    chars[idx] = replacement
    return "".join(chars)

def is_deep_affix(word):
    # Heuristic for deeply suffixed Turkish words
    suffixes = ['lar', 'ler', 'dan', 'den', 'dak', 'dek', 'lik', 'lük', 'miz', 'mız', 'niz', 'nız', 'dir', 'dirler', 'eceg', 'eceğ', 'acak', 'acağ', 'ebil', 'abil']
    match_count = sum(1 for s in suffixes if s in word)
    return len(word) >= 12 and match_count >= 2

import json

def build_benchmark():
    records = []
    
    # Load circumflex classification if available
    circumflex_json_path = BASE_DIR / "files" / "tdk_circumflex.json"
    mandatory_set = set()
    both_accepted_set = set()
    if circumflex_json_path.exists():
        with open(circumflex_json_path, encoding='utf-8') as f:
            cdata = json.load(f)
            mandatory_set = {v.lower() for v in cdata.get("mandatory_circumflex", {}).values()}
            both_accepted_set = {v.lower() for v in cdata.get("both_accepted", {}).values()}
            both_accepted_set.update({k.lower() for k in cdata.get("both_accepted", {}).keys()})

    # 1. Circumflex Category (Sourced from TDK)
    if TDK_FILE.exists():
        with open(TDK_FILE, encoding='utf-8') as f:
            tdk_words = [line.strip() for line in f if line.strip()]
        
        tdk_words_set = {w.lower() for w in tdk_words}
        circumflex_words = [w for w in tdk_words if re.search(r'[âîûÂÎÛ]', w)]
        
        valid_circumflex_candidates = []
        for w in circumflex_words:
            inp = w.translate(str.maketrans({'â': 'a', 'î': 'i', 'û': 'u', 'Â': 'A', 'Î': 'I', 'Û': 'U'}))
            if inp == w:
                continue
            
            # Tokenize word/phrase into individual tokens
            gold_tokens = re.findall(r'[a-zA-ZçÇğĞıİöÖşŞüÜâîûÂÎÛ]+', w)
            inp_tokens = re.findall(r'[a-zA-ZçÇğĞıİöÖşŞüÜâîûÂÎÛ]+', inp)
            
            has_mandatory = False
            has_both_accepted_only = False
            
            for gt, it in zip(gold_tokens, inp_tokens):
                if gt != it:
                    gt_low = gt.lower()
                    it_low = it.lower()
                    
                    # Check if plain token is in TDK or both_accepted
                    if it_low in tdk_words_set or gt_low in both_accepted_set or it_low in both_accepted_set:
                        has_both_accepted_only = True
                    elif gt_low in mandatory_set or it_low not in tdk_words_set:
                        has_mandatory = True
            
            # Only include if there is at least one mandatory circumflex token and no purely valid dual-accepted substitution
            if has_mandatory and not has_both_accepted_only:
                valid_circumflex_candidates.append((w, inp))

        for w, inp in random.sample(valid_circumflex_candidates, min(600, len(valid_circumflex_candidates))):
            records.append({
                'gold': w,
                'input': inp,
                'category': 'circumflex',
                'complexity': 'simple_suffix' if "'" in w else 'stem',
                'source': 'tdk_lexicon'
            })
    
    # 2. Deep Affix Category (Sourced from Magazine Corpus)
    if MAGAZINE_FILE.exists():
        with open(MAGAZINE_FILE, encoding='utf-8') as f:
            tokens = re.findall(r'\b[a-zA-ZçÇğĞıİöÖşŞüÜâîûÂÎÛ]+\b', f.read())
        
        unique_tokens = list(set(tokens))
        deep_words = [w for w in unique_tokens if is_deep_affix(w.lower())]
        
        for w in random.sample(deep_words, min(600, len(deep_words))):
            records.append({
                'gold': w,
                'input': generate_keyboard_typo(w),
                'category': 'deep_affix',
                'complexity': 'deep_suffix',
                'source': 'press_corpus'
            })

        # 3. ASCII Stripped Category
        sample_ascii_base = random.sample(unique_tokens, min(1000, len(unique_tokens)))
        ascii_count = 0
        for w in sample_ascii_base:
            stripped = w.translate(TURKISH_ASCII_MAP)
            if stripped != w:
                records.append({
                    'gold': w,
                    'input': stripped,
                    'category': 'ascii_stripped',
                    'complexity': 'simple_suffix' if len(w) > 8 else 'stem',
                    'source': 'synthetic'
                })
                ascii_count += 1
                if ascii_count >= 500:
                    break

        # 4. Keyboard Typo Category
        sample_kb_base = random.sample(unique_tokens, min(1000, len(unique_tokens)))
        kb_count = 0
        for w in sample_kb_base:
            typo = generate_keyboard_typo(w)
            if typo != w:
                records.append({
                    'gold': w,
                    'input': typo,
                    'category': 'keyboard_typo',
                    'complexity': 'simple_suffix' if len(w) > 8 else 'stem',
                    'source': 'synthetic'
                })
                kb_count += 1
                if kb_count >= 500:
                    break

    # 5. Real Wiki Typo Category (Sampled from existing verified typo pairs)
    v3_file = DATA_DIR / "official_test_v3_fixed.csv"
    if v3_file.exists():
        with open(v3_file, encoding='utf-8') as f:
            reader = csv.DictReader(f)
            v3_rows = list(reader)
        
        for r in random.sample(v3_rows, min(600, len(v3_rows))):
            records.append({
                'gold': r['gold'],
                'input': r['input'],
                'category': 'real_wiki_typo',
                'complexity': 'simple_suffix',
                'source': 'wiki_diff'
            })

    # Write output
    with open(OUTPUT_FILE, 'w', encoding='utf-8', newline='') as f:
        fieldnames = ['gold', 'input', 'category', 'complexity', 'source']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    print(f"Successfully generated Turkspell Benchmark V1 with {len(records)} test pairs at: {OUTPUT_FILE}")

if __name__ == '__main__':
    build_benchmark()
