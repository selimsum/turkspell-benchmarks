import os
import glob
from pathlib import Path

turkspell_dir = Path("c:/gemini/turkspell")

print("Files in turkspell root:")
for f in turkspell_dir.iterdir():
    if f.is_file():
        print(f"  {f.name} ({f.stat().st_size} bytes)")

print("\nDirectories in turkspell:")
for d in turkspell_dir.iterdir():
    if d.is_dir() and not d.name.startswith('.'):
        print(f"  {d.name}/")
        for sub in d.iterdir():
            if sub.is_file():
                print(f"    {sub.name}")
