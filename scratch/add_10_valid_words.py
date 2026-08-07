import io
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

TR_DIC = Path('c:/gemini/turkspell/tr.dic')

NOUN_FULL_CHAIN = "∙∂≢∦≊∫∢≈∹≂∲∶∽≄≧∧∨≌∌≋∗∘∖⊎⊏⊐⊑⊒⊓⊔⊕"

new_stems = [
    f"bulabileceğiz/{NOUN_FULL_CHAIN}",
    f"gerçekleştirmemize/{NOUN_FULL_CHAIN}",
    f"ezelilik/{NOUN_FULL_CHAIN}",
    f"keyfilik/{NOUN_FULL_CHAIN}",
    f"mahallilik/{NOUN_FULL_CHAIN}",
    f"millicilik/{NOUN_FULL_CHAIN}",
    "millileştirilmek/≕",
    "neftileşmek/≕",
    f"neftileştirme/{NOUN_FULL_CHAIN}",
    "neftileştirmek/≕"
]

with open(TR_DIC, 'r', encoding='utf-8') as f:
    lines = [line.strip() for line in f if line.strip()]

header = lines[0]
entries = lines[1:]

for s in new_stems:
    if s not in entries:
        entries.append(s)

def turkish_lowercase(text):
    return text.replace('I', 'ı').replace('İ', 'i').lower()

entries_sorted = sorted(list(set(entries)), key=lambda x: turkish_lowercase(x.split('/')[0]))

with open(TR_DIC, 'w', encoding='utf-8') as f:
    f.write(str(len(entries_sorted)) + '\n')
    for e in entries_sorted:
        f.write(e + '\n')

print(f"Updated tr.dic. Total entries: {len(entries_sorted)}")
