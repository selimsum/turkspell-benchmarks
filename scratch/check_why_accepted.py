import io
import sys
import subprocess
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

words = [
    'imkansızlık', 'kafirlik', 'kalemkarlık', 'askerileştirmek', 'askerileşmek',
    'ziyankarlık', 'nikahsız', 'kağıtçılık', 'kağıtlı', 'nikahlanma',
    'sahtekarlık', 'tahripkarlık', 'halsizleşmek', 'hodkamlık', 'efkarlanma'
]

p = subprocess.Popen(['hunspell', '-d', 'c:/gemini/turkspell/tr', '-m'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
out, _ = p.communicate('\n'.join(words))

print("Hunspell morphological analysis (-m) output:")
print(out)
