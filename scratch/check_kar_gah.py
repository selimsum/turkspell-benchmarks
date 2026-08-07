import io
import sys
import re
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

dic_path = Path('c:/gemini/turkspell/tr.dic')

with open(dic_path, 'r', encoding='utf-8') as f:
    dic_lines = f.readlines()

print(f"Total entries in tr.dic: {len(dic_lines)-1}")

# Common Turkish suffixes/roots that require circumflex in TDK standard:
# -kâr (e.g. sahtekâr, sanatkar->sanatkâr, kalemkâr, ziyankâr, tahripkâr, sitemkâr, imankâr, cefakâr, fedakâr, hizmetkâr, vb.)
# -gâh (e.g. tezghâ->tezgâh, ordugâh, karargâh, istinatgâh, vb.)
# -hân / -hâne (e.g. dershâne, kütüphâne, vb.)
# -î (nisbet i'si: askerî, dinî, millî, zihni->zihnî, ilmi->ılmî/ilmî, vb.)

kar_stems = []
gah_stems = []
unaccented_nisbet = []

for line in dic_lines[1:]:
    stem = line.split('/')[0].strip()
    if stem.endswith('kar') and not stem.endswith('kâr') and stem not in {'kar', 'akar', 'bekar', 'efkar', 'cikar', 'hunkar', 'takar', 'yakar', 'rekar', 'otokar', 'oskar', 'bikar'}:
        kar_stems.append(stem)
    elif stem.endswith('gah') and not stem.endswith('gâh'):
        gah_stems.append(stem)

print(f"\nUnaccented '-kar' stems in tr.dic ({len(kar_stems)}):")
for s in kar_stems[:30]:
    print(f"  - {s}")

print(f"\nUnaccented '-gah' stems in tr.dic ({len(gah_stems)}):")
for s in gah_stems[:30]:
    print(f"  - {s}")
