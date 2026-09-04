# -*- coding: utf-8 -*-
"""Base loader and abstraction for benchmark suites."""
import csv
from pathlib import Path
from typing import List, Optional

from benchmark.metrics import is_suffix_stripped


def load_csv_pairs(path: Path, limit: Optional[int] = None) -> List[dict]:
    """Load test pairs from CSV with flexible header detection (gold, input)."""
    if not path.exists():
        raise FileNotFoundError(f"Benchmark dataset not found: {path}")

    rows: List[dict] = []
    with open(path, encoding="utf-8") as f:
        first_line = f.readline()
        f.seek(0)
        
        has_header = "gold" in first_line.lower() or "input" in first_line.lower()
        if has_header:
            reader = csv.DictReader(f)
            for r in reader:
                g = r.get("gold", "").strip()
                i = r.get("input", "").strip()
                if g or i:
                    if not is_suffix_stripped(g, i):
                        rows.append({"gold": g, "input": i, **r})
        else:
            reader = csv.reader(f)
            for parts in reader:
                if len(parts) >= 2:
                    g = parts[0].strip()
                    i = parts[1].strip()
                    if not is_suffix_stripped(g, i):
                        rows.append({"gold": g, "input": i})

    if limit and limit > 0:
        rows = rows[:limit]

    return rows
