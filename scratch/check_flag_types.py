import io
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

aff_path = Path('c:/gemini/turkspell/tr.aff')
dic_path = Path('c:/gemini/turkspell/tr.dic')

with open(aff_path, 'r', encoding='utf-8') as f:
    aff_sample = [f.readline() for _ in range(50)]

with open(dic_path, 'r', encoding='utf-8') as f:
    dic_sample = [f.readline() for _ in range(20)]

print("=== TR.AFF SAMPLE ===")
for line in aff_sample:
    if line.startswith('FLAG') or line.startswith('SFX') or line.startswith('PFX'):
        print(line.rstrip())

print("\n=== TR.DIC SAMPLE ===")
for line in dic_sample[5:15]:
    print(line.rstrip())
