import csv
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

for path in ['data/benchmark_tdk_only_v1.csv', 'data/benchmark_tdk_dd_v1.csv']:
    print("=== File:", path)
    with open(path, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, 2):
            if any(w in row['input'] or w in row['gold'] for w in ['bulabileceğiz', 'gerçekleştirmemize', 'güzergahımıza', 'güzergâhımıza']):
                print(f"L{i}: input='{row['input']}', gold='{row['gold']}'")
