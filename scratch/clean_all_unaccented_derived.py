import io
import sys
import csv
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

dic_path = Path('c:/gemini/turkspell/tr.dic')

# List of root mappings where unaccented substring is a misspelling of circumflexed TDK root
CIRCUMFLEX_ROOT_MAP = {
    'kağıt': 'kâğıt',
    'imkan': 'imkân',
    'nikah': 'nikâh',
    'kafir': 'kâfir',
    'kalemkar': 'kalemkâr',
    'sahtekar': 'sahtekâr',
    'tahripkar': 'tahripkâr',
    'ziyankar': 'ziyankâr',
    'sanatkar': 'sanatkâr',
    'bestekar': 'bestekâr',
    'hizmetkar': 'hizmetkâr',
    'cefakar': 'cefakâr',
    'fedakar': 'fedakâr',
    'sitemkar': 'sitemkâr',
    'huluskar': 'huluskâr',
    'kamillik': 'kâmillik',
    'kamil': 'kâmil',
    'hodkam': 'hodkâm',
    'istinatgah': 'istinâtgâh',
    'tezgah': 'tezgâh',
    'karargah': 'karargâh',
    'ordugah': 'ordugâh',
    'ikametgah': 'ikamettgâh',
    'padişah': 'padişah', # valid
    'dükkan': 'dükkân',
    'rüzgar': 'rüzgâr',
    'rüzgar': 'rüzgâr',
    'mükafat': 'mükâfat',
    'askeri': 'askerî',
    'dini': 'dinî',
    'ilmi': 'ilmî',
    'fenni': 'fennî',
    'hukuki': 'hukukî',
    'siyasi': 'siyasî',
    'tarihi': 'tarihî',
    'zaruri': 'zarurî',
    'tatminkar': 'tatminkâr',
    'ihmalkar': 'ihmalkâr',
    'vefakar': 'vefakâr',
    'halkaar': 'halkakâr',
    'metrukat': 'metrûkat',
    'zekavet': 'zekâvet',
    'mefkure': 'mefkûre',
    'istihkar': 'istihkâr',
    'müstakar': 'müstakâr',
}

# Preserve homonyms where BOTH are valid TDK entries
PRESERVED_HOMONYMS = {'hala', 'kar', 'ama', 'yar', 'kars', 'tarih', 'alem', 'dahi'}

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
    
    # Check if word contains any unaccented root that should be circumflexed
    replaced = word
    for unacc, circ in CIRCUMFLEX_ROOT_MAP.items():
        if unacc in replaced and replaced not in PRESERVED_HOMONYMS:
            # Avoid double replacing if it's already circumflexed
            if circ not in replaced:
                replaced = replaced.replace(unacc, circ)
    
    if replaced != word:
        cleaned_count += 1
        new_line = f"{replaced}/{flags}" if flags else f"{replaced}\n"
        new_word_lines.append(new_line)
    else:
        new_word_lines.append(line)

print(f"Replaced {cleaned_count} unaccented TDK entries with their circumflexed forms in tr.dic.")

# Deduplicate lines in tr.dic to avoid duplicate entries
unique_lines = []
seen = set()
for l in new_word_lines:
    if l not in seen:
        seen.add(l)
        unique_lines.append(l)

out_lines = [f"{len(unique_lines)}\n"] + unique_lines

with open(dic_path, 'w', encoding='utf-8') as f:
    f.writelines(out_lines)

print(f"Updated tr.dic written successfully with {len(unique_lines)} entries.")
