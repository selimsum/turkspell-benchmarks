import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

aff_path = 'c:/gemini/turkspell/tr.aff'
with open(aff_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

print(f"Original tr.aff line count: {len(lines)}")

corrupt_suffixes = ['larnınsan', 'lernceysen', 'larınsan', 'lerinsen', 'lerininsen', 'alarınınsan']

new_lines = []
removed = []

for line in lines:
    is_bad = False
    for bad in corrupt_suffixes:
        if f' 0 {bad} ' in line or f' 0 {bad}\n' in line or f' 0 {bad}\r\n' in line:
            is_bad = True
            removed.append(line.strip())
            break
    if not is_bad:
        new_lines.append(line)

print(f"Removed {len(removed)} corrupt suffix rules:")
for r in removed:
    print(" ", r)

with open(aff_path, 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print(f"Updated tr.aff line count: {len(new_lines)}")
