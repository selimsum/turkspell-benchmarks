import subprocess
import io
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

dd_path = Path('data/Dil_Dernegi_spelling_dictionary.txt')
turkspell_dic = 'c:/gemini/turkspell/tr'

words = []
with open(dd_path, encoding='utf-8') as f:
    for line in f:
        w = line.strip()
        if w and not w.startswith('#') and ' ' not in w and '-' not in w:
            words.append(w)

print(f"Total single-token words in Dil Derneği: {len(words)}")

p = subprocess.Popen(['hunspell', '-d', turkspell_dic, '-l'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
out, _ = p.communicate('\n'.join(words))

missing_in_turkspell = [w for w in out.splitlines() if w.strip()]
print(f"Missing single-token words in Turkspell: {len(missing_in_turkspell)}")
print("Sample missing words (first 30):")
for w in missing_in_turkspell[:30]:
    print(" ", w)
