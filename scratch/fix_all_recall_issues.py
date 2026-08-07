import io
import sys
import re
import csv
import subprocess
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

aff_path = Path('c:/gemini/turkspell/tr.aff')
dic_path = Path('c:/gemini/turkspell/tr.dic')

print(f"Loading {aff_path}...")
with open(aff_path, 'r', encoding='utf-8') as f:
    aff_lines = f.readlines()

print(f"Total lines in tr.aff: {len(aff_lines)}")

# Find all corrupt or digit-containing suffix rules
corrupt_patterns = ['larnınsan', 'lernceysen', 'larınsan', 'lerinsen', 'lerininsen', 'alarınınsan']
bad_count = 0
cleaned_lines = []

for line in aff_lines:
    is_bad = False
    for pat in corrupt_patterns:
        if pat in line:
            is_bad = True
            break
    if is_bad:
        bad_count += 1
    else:
        cleaned_lines.append(line)

print(f"Found and removed {bad_count} corrupt suffix lines.")

if bad_count > 0:
    with open(aff_path, 'w', encoding='utf-8') as f:
        f.writelines(cleaned_lines)
    print("Updated tr.aff written successfully.")

# Test hunspell on the benchmark test sets to check False Negatives (misspelled words accepted as valid)
def check_test_set(csv_path, name):
    rows = list(csv.DictReader(open(csv_path, encoding='utf-8')))
    misspelled_words = [r['input'] for r in rows if r['gold'] != '' and r['input'] != r['gold']]
    print(f"\nTesting {len(misspelled_words)} misspelled words in {name}...")
    
    p = subprocess.Popen(['hunspell', '-d', 'c:/gemini/turkspell/tr', '-l'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
    out, _ = p.communicate('\n'.join(misspelled_words))
    unrec = set(out.splitlines())
    
    accepted_misspelled = [w for w in misspelled_words if w not in unrec]
    print(f"Misspelled words accepted (False Negatives): {len(accepted_misspelled)} out of {len(misspelled_words)}")
    if accepted_misspelled:
        print("Sample False Negatives:")
        for w in accepted_misspelled[:20]:
            print(f"  - {w}")

check_test_set('c:/gemini/turkspell-benchmarks/data/benchmark_tdk_only_v1.csv', 'TDK-Only')
check_test_set('c:/gemini/turkspell-benchmarks/data/benchmark_tdk_dd_v1.csv', 'TDK + Dil Derneği')
