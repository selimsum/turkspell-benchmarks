import io
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

aff_path = Path('c:/gemini/turkspell/tr.aff')

with open(aff_path, 'r', encoding='utf-8') as f:
    aff_lines = f.readlines()

new_lines = []
added = False
for line in aff_lines:
    new_lines.append(line)
    if line.startswith('CHECKCASE') and not added:
        new_lines.append('CHECKNUM\n')
        added = True

with open(aff_path, 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print(f"Added CHECKNUM to tr.aff.")
