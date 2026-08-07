import csv
import io
import subprocess
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE = Path('c:/gemini/turkspell-benchmarks')
TURKSPELL = str(Path('c:/gemini/turkspell/tr'))
TEST_SET = BASE / 'data/benchmark_tdk_dd_v1.csv'

rows = list(csv.DictReader(open(TEST_SET, encoding='utf-8')))

# Filter rows where gold == input (correct words)
correct_rows = [r for r in rows if r['gold'] == '' or r['input'] == r['gold']]
correct_words = sorted(list(set([r['input'] for r in correct_rows])))

print(f"Total correct words in benchmark: {len(correct_words)}")

p = subprocess.Popen(['hunspell', '-d', TURKSPELL, '-l'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
out, _ = p.communicate('\n'.join(correct_words))

actual_false_positives = [w for w in out.splitlines() if w.strip()]

print(f"ACTUAL False Positives (Correct words rejected by Turkspell): {len(actual_false_positives)}")
print("Actual False Positives List:")
for w in actual_false_positives:
    print(f"  - {w}")
