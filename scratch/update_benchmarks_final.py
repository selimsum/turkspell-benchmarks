import csv
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def process_benchmark(path, is_dd=False):
    rows = []
    removed_multi_word = 0
    updated_nisbet = 0

    with open(path, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for r in reader:
            inp = r['input']
            gold = r['gold']

            # 1. Remove multi-word phrases (containing space)
            if ' ' in inp or ' ' in gold:
                removed_multi_word += 1
                continue

            # 2. For Dil Derneği benchmark, accept words without Nisbet İ'si (gold containing 'î')
            if is_dd and 'î' in gold:
                r['gold'] = inp
                updated_nisbet += 1

            rows.append(r)

    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"[{path}] Remaining rows: {len(rows)} | Removed multi-word: {removed_multi_word} | Updated Nisbet İ'si (gold=input): {updated_nisbet}")

process_benchmark('data/benchmark_tdk_only_v1.csv', is_dd=False)
process_benchmark('data/benchmark_tdk_dd_v1.csv', is_dd=True)
