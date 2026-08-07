import io
import sys
import csv
import subprocess
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Find all False Positives (valid words rejected by Turkspell)
def get_fps(csv_path):
    rows = list(csv.DictReader(open(csv_path, encoding='utf-8')))
    valid_words = [r['input'] for r in rows if r['gold'] == r['input']]
    
    p = subprocess.Popen(['hunspell', '-d', 'c:/gemini/turkspell/tr', '-l'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
    out, _ = p.communicate('\n'.join(valid_words))
    unrec = set(out.splitlines())
    
    fps = [w for w in valid_words if w in unrec]
    return fps

fps_tdk = get_fps('c:/gemini/turkspell-benchmarks/data/benchmark_tdk_only_v1.csv')
print(f"Total False Positives in TDK-Only: {len(fps_tdk)}")
print("Sample False Positives (valid words rejected):")
for w in fps_tdk[:30]:
    print(f"  - {w}")
