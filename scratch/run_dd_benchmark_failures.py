import csv
import io
import subprocess
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE = Path('c:/gemini/turkspell-benchmarks')
TURKSPELL = str(Path('c:/gemini/turkspell/tr'))
TEST_SET = BASE / 'data/benchmark_tdk_dd_v1.csv'

rows = []
with open(TEST_SET, encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for r in reader:
        rows.append(r)

words = list(set([r['input'] for r in rows]))

p = subprocess.Popen(['hunspell', '-d', TURKSPELL, '-l'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
out, _ = p.communicate('\n'.join(words))
unrec_set = set(out.splitlines())

false_positives = []
false_negatives = []

for r in rows:
    inp = r['input']
    gold = r['gold']
    is_misspelled = (gold != '' and inp != gold)
    flagged = (inp in unrec_set)

    if not is_misspelled and flagged:
        false_positives.append(inp)
    elif is_misspelled and not flagged:
        false_negatives.append((inp, gold))

tp = sum(1 for r in rows if (r['gold'] != '' and r['input'] != r['gold']) and r['input'] in unrec_set)
fp = len(false_positives)
tn = sum(1 for r in rows if (r['gold'] == '' or r['input'] == r['gold']) and r['input'] not in unrec_set)
fn = len(false_negatives)

prec = tp / (tp + fp) if (tp + fp) else 0
rec = tp / (tp + fn) if (tp + fn) else 0
f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0

print(f"BENCHMARK: TDK + Dil Derneği (Total: {len(rows)} test items)")
print(f"Precision: {prec*100:.2f}% | Recall: {rec*100:.2f}% | F1: {f1*100:.2f}%")
print(f"False Positives (Valid words rejected): {fp}")
print(f"False Negatives (Misspelled words accepted): {fn}\n")

print("=== 1. FALSE POSITIVES (Valid words wrongly flagged as misspelled) ===")
for word in sorted(false_positives):
    print(f"  - {word}")

print(f"\n=== 2. FALSE NEGATIVES ({len(false_negatives)} misspelled words wrongly accepted as valid) ===")
for inp, g in sorted(false_negatives, key=lambda x: x[0]):
    print(f"  - Input: '{inp}' | Expected (Gold): '{g}'")
