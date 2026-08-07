import csv
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

path = 'data/benchmark_tdk_dd_v1.csv'
words = {'savcılarının', 'tablosunun', 'miniklerimize', 'tutmuyorsa', 'çizebiliyorlar', 'zehirliyormuş', 'öğrenmeliler', 'etkilememektedir'}

with open(path, encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for i, r in enumerate(reader, 2):
        if r['input'] in words or r['gold'] in words:
            print(f"L{i}: input='{r['input']}', gold='{r['gold']}'")
