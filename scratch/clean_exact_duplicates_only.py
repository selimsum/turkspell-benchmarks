import io
import sys
import csv
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

dic_path = Path('c:/gemini/turkspell/tr.dic')

with open(dic_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

header = lines[0]
word_lines = lines[1:]

word_set = set()
for line in word_lines:
    w = line.split('/')[0].strip()
    word_set.add(w)

def decircumflex(s):
    return s.replace('â', 'a').replace('Â', 'A').replace('î', 'i').replace('Î', 'İ').replace('û', 'u').replace('Û', 'U')

PRESERVED_HOMONYMS = {'hala', 'kar', 'ama', 'yar', 'kars', 'tarih', 'alem', 'dahi'}

duplicates_to_remove = set()
for w in word_set:
    if any(c in w for c in 'âÂîÎûÛ'):
        unacc = decircumflex(w)
        if unacc != w and unacc in word_set and unacc not in PRESERVED_HOMONYMS:
            duplicates_to_remove.add(unacc)

print(f"Found {len(duplicates_to_remove)} exact unaccented duplicate words to remove from tr.dic.")

new_word_lines = []
for line in word_lines:
    w = line.split('/')[0].strip()
    if w not in duplicates_to_remove:
        new_word_lines.append(line)

print(f"Filtered dictionary count: {len(new_word_lines)}")

out_lines = [f"{len(new_word_lines)}\n"] + new_word_lines

with open(dic_path, 'w', encoding='utf-8') as f:
    f.writelines(out_lines)

print("tr.dic updated cleanly with exact duplicate removal.")
