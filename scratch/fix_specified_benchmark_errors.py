import csv
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

corrections = {
    'KELIME': 'KELİME',
    'KRONOLOJI': 'KRONOLOJİ',
    'PASIFIK': 'PASİFİK',
    'SILAHLANMA': 'SİLAHLANMA',
    'batıni': 'Batıni',
    'güzergahımıza': 'güzergâhımıza'
}

for path in ['data/benchmark_tdk_only_v1.csv', 'data/benchmark_tdk_dd_v1.csv']:
    rows = []
    updated = 0
    with open(path, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for r in reader:
            if r['input'] in corrections:
                r['gold'] = corrections[r['input']]
                updated += 1
            rows.append(r)

    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Updated {updated} entries in {path}")
