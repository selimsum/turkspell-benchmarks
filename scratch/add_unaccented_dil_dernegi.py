import io
import os
import subprocess
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

TURKSPELL_DIR = Path('c:/gemini/turkspell')
RAW_DATA_DIR = TURKSPELL_DIR / 'raw_data'
DD_FILE = RAW_DATA_DIR / 'dil_dernegi_words.txt'
TDK_FILE = RAW_DATA_DIR / 'tdk_pdf_words.txt'
TR_DIC = TURKSPELL_DIR / 'tr.dic'

def turkish_lowercase(text):
    return text.replace('I', 'ı').replace('İ', 'i').lower()

def strip_accents(word):
    return word.replace('â', 'a').replace('Â', 'a').replace('î', 'i').replace('Î', 'i').replace('û', 'u').replace('Û', 'u')

# 1. Read Dil Derneği words
dd_words = set()
dd_original = {}

with open(DD_FILE, encoding='utf-8') as f:
    for line in f:
        w = line.strip().split(',')[0].strip()
        if not w or w.startswith('#') or ' ' in w or any(c.isdigit() for c in w):
            continue
        lower = turkish_lowercase(w)
        unaccented = strip_accents(lower)
        dd_words.add(unaccented)
        if unaccented not in dd_original:
            dd_original[unaccented] = strip_accents(w)

print(f"Total unaccented Dil Derneği single-token words: {len(dd_words)}")

# 2. Test against Hunspell tr.dic
dd_list = sorted(list(dd_words))
p = subprocess.Popen(['hunspell', '-d', str(TURKSPELL_DIR / 'tr'), '-l'],
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                     text=True, encoding='utf-8')
out, _ = p.communicate('\n'.join(dd_list))
unrecognized_unaccented_dd = [w.strip() for w in out.splitlines() if w.strip()]

print(f"Unaccented Dil Derneği words missing in Turkspell: {len(unrecognized_unaccented_dd)}")

# Print sample
print("Sample missing unaccented Dil Derneği words (first 50):")
for w in unrecognized_unaccented_dd[:50]:
    print(f"  - {w}")
