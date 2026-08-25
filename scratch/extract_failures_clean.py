import sys, csv, unicodedata, subprocess, io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE = Path('c:/gemini/turkspell-benchmarks')
TURKSPELL_DIR = Path('c:/gemini/turkspell')
DATA_DIR = BASE / 'data'
TURKSPELL_BASE = str(TURKSPELL_DIR / 'tr')

def normalize_word(s):
    if not s: return ''
    s = unicodedata.normalize('NFC', s)
    s = s.replace('’', "'").replace('‘', "'")
    s = s.replace('I', 'ı').replace('İ', 'i').lower()
    return s

def load_test_set(path):
    rows = []
    with open(path, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)
    return rows

def hspell_l(words, dic):
    res = subprocess.run(['hunspell', '-d', dic, '-l'], input='\n'.join(words)+'\n', capture_output=True, text=True, encoding='utf-8')
    return {w.strip() for w in res.stdout.split('\n') if w.strip()}

for name, path in [('Mukayese V1 Clean', DATA_DIR / 'official_test_v1_clean.csv'), ('Mukayese V2 Clean', DATA_DIR / 'official_test_v2_clean.csv')]:
    rows = load_test_set(path)
    inputs = [r['input'] for r in rows]
    golds = [r['gold'] for r in rows]
    unrec = {normalize_word(w) for w in hspell_l(inputs, TURKSPELL_BASE)}
    
    fps = [] # False positives
    fns = [] # False negatives
    
    for inp, gold in zip(inputs, golds):
        is_typo = normalize_word(inp) != normalize_word(gold)
        is_flagged = normalize_word(inp) in unrec
        if is_typo and not is_flagged:
            fns.append((inp, gold))
        elif not is_typo and is_flagged:
            fps.append(inp)
            
    print(f'=== {name} ===')
    print(f'False Positives ({len(fps)} words):')
    for w in sorted(set(fps)):
        print(f'  - {w}')
    print(f'\nFalse Negatives ({len(fns)} words):')
    for inp_w, gold_w in sorted(set(fns)):
        print(f'  - Input: "{inp_w}" | Expected (Gold): "{gold_w}"')
    print('\n' + '='*60 + '\n')
