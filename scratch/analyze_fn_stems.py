import subprocess, sys, io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

fns = [
    'ayakladırmaya', 'değiştirer', 'dillendirildiğ', 'donurmam', 'dönüşüre',
    'gelimlinin', 'güzellernin', 'kargolamadığı', 'kayetmesek', 'kesinleşirmeleri',
    'küfretmenim', 'silahladırıp', 'sıkışttırma', 'uğratrsanız', 'vurmamım',
    'yakalamanmışız', 'yasallaşırmıştı', 'çakırmayan', 'çoğalıldı',
    'aysalardır', 'bakicısıyla', 'bağlanmalınım', 'elmeye', 'emişsinizdir',
    'etkinleştirim', 'görede', 'ilalarda', 'kasya', 'kurunr', 'mihraklarnın',
    'okumamakça', 'okunduran', 'sahiniz', 'silkelenr', 'tanabilecekken',
    'tıklarındaki', 'yumular', 'öllüleri'
]

unique_fns = sorted(list(set(fns)))

p = subprocess.Popen(['hunspell', '-d', 'c:/gemini/turkspell/tr', '-m'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
out, _ = p.communicate(input=('\n'.join(unique_fns) + '\n').encode('utf-8'))
lines = [l.strip() for l in out.decode('utf-8', errors='ignore').split('\n') if l.strip()]

for fn, line in zip(unique_fns, lines):
    print(f'{fn:<22} -> {line}')
