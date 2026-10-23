# -*- coding: utf-8 -*-
"""Base loader and abstraction for benchmark suites."""
import csv
from pathlib import Path
from typing import List, Optional

from benchmark.metrics import is_suffix_stripped


def _round_robin_by_group(rows: List[dict], count: int) -> List[dict]:
    """Select up to `count` rows round-robin across slice/category groups."""
    if count >= len(rows):
        return rows
    groups = {}
    for r in rows:
        key = r.get("slice") or r.get("category") or "_default"
        groups.setdefault(key, []).append(r)
    if len(groups) <= 1:
        return rows[:count]
    selected = []
    group_lists = list(groups.values())
    idx = 0
    while len(selected) < count:
        added_any = False
        for glist in group_lists:
            if idx < len(glist):
                selected.append(glist[idx])
                added_any = True
                if len(selected) >= count:
                    break
        if not added_any:
            break
        idx += 1
    return selected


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
                g = (r.get("gold") or "").strip()
                i = (r.get("input") or "").strip()
                if g and i:
                    if not is_suffix_stripped(g, i):
                        rows.append({**r, "gold": g, "input": i})
        else:
            reader = csv.reader(f)
            for parts in reader:
                if len(parts) >= 2:
                    g = parts[0].strip()
                    i = parts[1].strip()
                    if g and i and not is_suffix_stripped(g, i):
                        rows.append({"gold": g, "input": i})

    if limit and limit > 0 and len(rows) > limit:
        clean_rows = [r for r in rows if r["gold"] == r["input"]]
        miss_rows = [r for r in rows if r["gold"] != r["input"]]
        if clean_rows and miss_rows:
            half = limit // 2
            c_sub = _round_robin_by_group(clean_rows, min(half, len(clean_rows)))
            m_sub = _round_robin_by_group(miss_rows, limit - len(c_sub))
            if len(c_sub) + len(m_sub) < limit:
                c_sub = _round_robin_by_group(clean_rows, limit - len(m_sub))
            combined = []
            for idx in range(max(len(c_sub), len(m_sub))):
                if idx < len(c_sub):
                    combined.append(c_sub[idx])
                if idx < len(m_sub):
                    combined.append(m_sub[idx])
            rows = combined[:limit]
        else:
            rows = _round_robin_by_group(rows, limit)

    return rows
