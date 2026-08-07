import io
import sys
import re
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

aff_path = Path('c:/gemini/turkspell/tr.aff')

with open(aff_path, 'r', encoding='utf-8') as f:
    aff_lines = f.readlines()

print(f"Top 30 lines of tr.aff:")
for i, line in enumerate(aff_lines[:30], 1):
    print(f"{i:2d}: {line.rstrip()}")

digit_suffix_rules = []
for line in aff_lines:
    if line.startswith('SFX') or line.startswith('PFX'):
        # Check if suffix line contains any digits in the strip/append fields
        parts = line.split()
        if len(parts) >= 4:
            app = parts[3]
            # Check if appended string contains digits
            if any(c in app for c in '0123456789'):
                # Ignore '0' which means empty strip/append in Hunspell syntax
                if app != '0':
                    digit_suffix_rules.append(line.rstrip())

print(f"\nFound {len(digit_suffix_rules)} suffix rules appending digits:")
for r in digit_suffix_rules[:20]:
    print("  ", r)
