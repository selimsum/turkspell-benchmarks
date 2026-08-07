import io
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

dic_path = Path('c:/gemini/turkspell/tr.dic')

CIRCUMFLEX_ROOT_MAP = {
    'kar': 'kâr', # for suffix -kar / -karlık / -karca
    'katip': 'kâtip',
    'şikayet': 'şikâyet',
    'hikaye': 'hikâye',
    'arzuhal': 'arzuhâl',
    'hemhal': 'hemhâl',
    'Kabe': 'Kâbe',
    'Hakkari': 'Hakkâri',
    'Devrekani': 'Devrekâni',
    'İslahiye': 'İslâhiye',
    'mekkare': 'mekkâre',
    'kahil': 'kâhil',
    'mania': 'mânia',
    'lacivert': 'lâcivert',
    'yarence': 'yârence',
    'isyan': 'isyân',
    'efkar': 'efkâr',
    'laf': 'lâf',
    'lazım': 'lâzım',
    'mali': 'mâlî',
    'hakim': 'hâkim',
    'cahil': 'câhil',
    'malik': 'mâlik',
    'nasır': 'nâsır',
    'pak': 'pâk',
    'razı': 'râzı',
    'sabit': 'sâbit',
    'sadık': 'sâdık',
    'saf': 'sâf',
    'sahip': 'sâhip',
    'sakin': 'sâkin',
    'salih': 'sâlih',
    'tabi': 'tâbi',
    'vakıf': 'vâkıf',
    'vakit': 'vâkit',
    'vali': 'vâli',
    'zabit': 'zâbit',
    'zalim': 'zâlim',
    'zaten': 'zâten',
    'kafi': 'kâfi',
    'kabil': 'kâbil',
    'kabih': 'kâbih',
    'kadir': 'kâdir',
    'kafiye': 'kâfiye',
    'kahin': 'kâhin',
    'kaide': 'kâide',
    'kail': 'kâil',
    'kaim': 'kâim',
    'kaiş': 'kâiş',
    'kalıp': 'kâlıp', # note: check
}

PRESERVED_HOMONYMS = {'hala', 'kar', 'ama', 'yar', 'kars', 'tarih', 'alem', 'dahi', 'laf', 'kalıp', 'saf', 'pak', 'razı', 'vakit', 'vali', 'tabi'}

with open(dic_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

header = lines[0]
word_lines = lines[1:]

cleaned_count = 0
new_word_lines = []

for line in word_lines:
    parts = line.split('/', 1)
    word = parts[0].strip()
    flags = parts[1] if len(parts) > 1 else ''
    
    replaced = word
    for unacc, circ in CIRCUMFLEX_ROOT_MAP.items():
        if unacc in PRESERVED_HOMONYMS:
            continue
        if unacc in replaced and circ not in replaced:
            # For 'kar' (kâr), ensure it's at end of word or part of -kâr- suffix/root like isyankarlık -> isyankârlık
            if unacc == 'kar':
                if replaced.endswith('kar') or 'karl' in replaced or 'karh' in replaced or 'karc' in replaced:
                    replaced = replaced.replace('kar', 'kâr')
            else:
                replaced = replaced.replace(unacc, circ)
    
    if replaced != word:
        cleaned_count += 1
        new_line = f"{replaced}/{flags}" if flags else f"{replaced}\n"
        new_word_lines.append(new_line)
    else:
        new_word_lines.append(line)

print(f"Replaced {cleaned_count} unaccented TDK entries in tr.dic.")

unique_lines = []
seen = set()
for l in new_word_lines:
    if l not in seen:
        seen.add(l)
        unique_lines.append(l)

out_lines = [f"{len(unique_lines)}\n"] + unique_lines

with open(dic_path, 'w', encoding='utf-8') as f:
    f.writelines(out_lines)

print(f"Updated tr.dic written with {len(unique_lines)} entries.")
