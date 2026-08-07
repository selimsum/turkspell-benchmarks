import io
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

dic_path = Path('c:/gemini/turkspell/tr.dic')

words_to_check = ['imkansız', 'imkânsız', 'dini', 'dinî', 'aciz', 'âciz', 'kağıt', 'kâğıt', 'dahil', 'dâhil', 'sanatkar', 'sanatkâr']

with open(dic_path, 'r', encoding='utf-8') as f:
    for line in f:
        word = line.split('/')[0].strip()
        if word in words_to_check:
            print(f"Found in tr.dic: {line.strip()}")
