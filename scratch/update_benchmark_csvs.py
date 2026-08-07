import csv
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

valid_words = {'mevzilerimden', 'formumca', 'kakacaklardı', 'afişlet'}

for path in ['data/benchmark_tdk_only_v1.csv', 'data/benchmark_tdk_dd_v1.csv']:
    rows = []
    updated_count = 0
    with open(path, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for row in reader:
            if row['input'] in valid_words:
                row['gold'] = row['input']
                updated_count += 1
            rows.append(row)
            
    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
        
    print(f"Updated {updated_count} rows in {path}")
