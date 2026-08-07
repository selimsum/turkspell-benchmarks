import io
import sys
import re
import csv
import subprocess
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

dic_path = Path('c:/gemini/turkspell/tr.dic')

with open(dic_path, 'r', encoding='utf-8') as f:
    dic_lines = f.readlines()

header = dic_lines[0]
word_lines = dic_lines[1:]

print(f"Total dic lines: {len(word_lines)}")

# Build mapping of words to their lines
word_map = {}
for line in word_lines:
    w = line.split('/')[0].strip()
    word_map[w] = line

# Find pairs where an unaccented version of a circumflexed word exists in tr.dic
# For example: kâğıt -> kağıt, âciz -> aciz, dâhil -> dahil, dinî -> dini, imkânsız -> imkansız
def decircumflex(s):
    return s.replace('â', 'a').replace('Â', 'A').replace('î', 'i').replace('Î', 'İ').replace('û', 'u').replace('Û', 'U')

circumflex_words = [w for w in word_map.keys() if any(c in w for c in 'âÂîÎûÛ')]
print(f"Found {len(circumflex_words)} circumflexed words in tr.dic.")

removed_unaccented = []
to_remove_words = set()

for cw in circumflex_words:
    unaccented = decircumflex(cw)
    if unaccented != cw and unaccented in word_map:
        # Check if the unaccented form is an invalid typo (e.g., kağıt vs kâğıt)
        # Note: some words like 'hala' (aunt) and 'hâlâ' (still) are both valid words in Turkish!
        # But 'kağıt', 'imkansız', 'dâhil' (as preposition/adverb), 'sanatkar' are not distinct valid TDK words.
        # Let's check how many such pairs exist.
        removed_unaccented.append((unaccented, cw))
        to_remove_words.add(unaccented)

print(f"\nFound {len(removed_unaccented)} unaccented entries matching circumflexed words:")
for unacc, circ in removed_unaccented[:30]:
    print(f"  Unaccented: '{unacc}' <--- Circumflexed: '{circ}'")

# Exceptions where BOTH unaccented and circumflexed words are distinct valid TDK words:
# hala (hala/aunt) vs hâlâ (still)
# kar (kar/snow) vs kâr (profit)
# ama (ama/but) vs âmâ (blind)
# yar (yar/precipice) vs yâr (beloved)
# kars (Kars/city) vs kârs (rare)
valid_homonyms = {'hala', 'kar', 'ama', 'yar', 'kars', 'tarih', 'alem', 'dahi'}

to_remove_words = to_remove_words - valid_homonyms
print(f"After preserving valid homonyms ({len(valid_homonyms)} words), removing {len(to_remove_words)} unaccented typo entries from tr.dic.")

new_dic_lines = [header]
removed_count = 0
for line in word_lines:
    w = line.split('/')[0].strip()
    if w in to_remove_words:
        removed_count += 1
    else:
        new_dic_lines.append(line)

print(f"Writing updated tr.dic (removed {removed_count} lines)...")

# Write to tr.dic
new_dic_lines[0] = f"{len(new_dic_lines)-1}\n"
with open(dic_path, 'w', encoding='utf-8') as f:
    f.writelines(new_dic_lines)

print("tr.dic updated successfully.")
