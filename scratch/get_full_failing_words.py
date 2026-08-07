import csv
import io
import subprocess
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE = Path('c:/gemini/turkspell-benchmarks')
TURKSPELL = str(Path('c:/gemini/turkspell/tr'))

def get_failures(path):
    rows = [r for r in csv.DictReader(open(path, encoding='utf-8'))]
    words = list(set([r['input'] for r in rows]))

    p = subprocess.Popen(['hunspell', '-d', TURKSPELL, '-l'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
    out, _ = p.communicate('\n'.join(words))
    unrec_set = set(out.splitlines())

    fps = []
    fns = []

    for r in rows:
        inp = r['input']
        gold = r['gold']
        is_misspelled = (gold != '' and inp != gold)
        flagged = (inp in unrec_set)

        if not is_misspelled and flagged:
            fps.append(inp)
        elif is_misspelled and not flagged:
            fns.append((inp, gold))

    return sorted(list(set(fps))), sorted(fns, key=lambda x: x[0])

fps_dd, fns_dd = get_failures(BASE / 'data/benchmark_tdk_dd_v1.csv')
fps_tdk, fns_tdk = get_failures(BASE / 'data/benchmark_tdk_only_v1.csv')

print(f"=== TDK + DIL DERNEĞI BENCHMARK ===")
print(f"False Positives ({len(fps_dd)} valid words rejected by Turkspell):")
for w in fps_dd:
    print(f"  - {w}")

print(f"\nFalse Negatives ({len(fns_dd)} misspelled words accepted by Turkspell):")
for inp, g in fns_dd:
    print(f"  - Input: '{inp}' | Expected: '{g}'")

print(f"\n\n=== TDK-ONLY BENCHMARK ===")
print(f"False Positives ({len(fps_tdk)} valid words rejected by Turkspell):")
for w in fps_tdk:
    print(f"  - {w}")

print(f"\nFalse Negatives ({len(fns_tdk)} misspelled words accepted by Turkspell):")
for inp, g in fns_tdk:
    print(f"  - Input: '{inp}' | Expected: '{g}'")
