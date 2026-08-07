import csv
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sec2 = ['topraklarınsan', 'teknolojilerinsen', 'görüntülerinsen', 'mevzilerimden', 'formumca', 'kakacaklardı', 'afişlet', 'karsızca', 'alimlik', 'hakimevi', 'aglarla', 'Alkolsuz', 'sekilden', 'sekillendirin']

for path in ['data/benchmark_tdk_only_v1.csv', 'data/benchmark_tdk_dd_v1.csv']:
    print('=== File:', path)
    with open(path, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            if row['input'] in sec2 or row['gold'] in sec2:
                print(f"Line {i+2}: input='{row['input']}', gold='{row['gold']}'")
