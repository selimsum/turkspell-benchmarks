import sys, io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

aff_path = Path("c:/gemini/turkspell/tr.aff")
if aff_path.exists():
    with open(aff_path, 'r', encoding='utf-8', errors='ignore') as f:
        for i in range(100):
            line = f.readline()
            if not line: break
            if any(line.startswith(k) for k in ['SET', 'FLAG', 'TRY', 'KEY', 'MAP', 'REP', 'ICONV', 'OCONV', 'WORDCHARS']):
                print(line.strip())
