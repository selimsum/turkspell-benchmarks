# -*- coding: utf-8 -*-
"""Deterministic compilation script for Turkspell Benchmark v1.

Merges Empirical V4 and Official Gold V4 datasets into a unified,
production-grade benchmark repository under data/active/v1/.
"""
import csv
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

# Add root directory to sys.path
BASE_DIR = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(BASE_DIR))

from benchmark.config import DATASETS

OUT_DIR = BASE_DIR / "data" / "active" / "v1"


def sha256_file(filepath: Path) -> str:
    """Compute SHA-256 over file contents normalized to LF for cross-platform determinism."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        content = f.read()
    h.update(content.replace(b"\r\n", b"\n"))
    return h.hexdigest()


def normalize_turkish(s: str) -> str:
    return s.replace("I", "ı").replace("İ", "i").lower().strip()


def build_v1():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading Empirical V4 datasets (source)...")
    v4_archive_dir = BASE_DIR / "data" / "archive" / "v4"
    v4_active_dir = BASE_DIR / "data" / "active" / "v4"
    v4_dir = v4_active_dir if v4_active_dir.exists() else v4_archive_dir

    v4_clean_path = v4_dir / "bench_v4_clean.csv"
    v4_miss_path = v4_dir / "bench_v4_misspelled.csv"

    with open(v4_clean_path, encoding="utf-8") as f:
        v4_clean_rows = list(csv.DictReader(f))

    with open(v4_miss_path, encoding="utf-8") as f:
        v4_miss_rows = list(csv.DictReader(f))

    print(f"  V4 Clean: {len(v4_clean_rows)} rows")
    print(f"  V4 Misspelled: {len(v4_miss_rows)} rows")

    print("\nLoading Gold V4 datasets...")
    gold_tdk_path = DATASETS["gold_v4_tdk_only"]
    gold_dd_path = DATASETS["gold_v4_tdk_dd"]

    with open(gold_tdk_path, encoding="utf-8") as f:
        gold_tdk_rows = list(csv.DictReader(f))

    with open(gold_dd_path, encoding="utf-8") as f:
        gold_dd_rows = list(csv.DictReader(f))

    print(f"  Gold TDK: {len(gold_tdk_rows)} rows")
    print(f"  Gold DD: {len(gold_dd_rows)} rows")

    # 1. Clean Controls
    # Collect clean from V4 (5,000) and Gold TDK (187 where gold == input)
    clean_entries: Dict[str, dict] = {}

    for r in v4_clean_rows:
        inp = r["input"].strip()
        key = normalize_turkish(inp)
        clean_entries[key] = {
            "input": inp,
            "gold": inp,
            "slice": "clean_control",
            "frequency_tier": r.get("frequency_tier", ""),
            "complexity": r.get("complexity", ""),
            "source": "v4_clean_authority",
            "notes": r.get("notes", ""),
        }

    for r in gold_tdk_rows:
        inp = r["input"].strip()
        gold = r["gold"].strip()
        if inp == gold and inp:
            key = normalize_turkish(inp)
            if key not in clean_entries:
                clean_entries[key] = {
                    "input": inp,
                    "gold": gold,
                    "slice": "clean_control",
                    "frequency_tier": "gold_v4_authority",
                    "complexity": r.get("complexity", "stem"),
                    "source": f"gold_v4_{r.get('source', 'lexicon')}",
                    "notes": f"category:{r.get('category', '')}",
                }

    clean_list = list(clean_entries.values())
    clean_list.sort(key=lambda x: normalize_turkish(x["input"]))
    for idx, item in enumerate(clean_list, 1):
        item["id"] = idx

    print(f"\nUnified Clean Controls: {len(clean_list)} items")

    # 2. Misspelled Rows under TDK standard
    cat_to_slice = {
        "real_wiki_typo": "empirical_real",
        "deep_affix": "deep_affix",
        "ascii_stripped": "diacritic_ascii",
        "circumflex": "orthography_circumflex",
        "keyboard_typo": "keyboard_levenshtein",
    }

    tdk_miss_entries: Dict[str, dict] = {}

    # Load V4 misspelled rows first
    for r in v4_miss_rows:
        inp = r["input"].strip()
        gold = r["gold"].strip()
        if inp and gold and inp != gold and " " not in inp and " " not in gold:
            key = normalize_turkish(inp)
            tdk_miss_entries[key] = {
                "slice": r.get("slice", "misspelled"),
                "input": inp,
                "gold": gold,
                "frequency_tier": r.get("frequency_tier", ""),
                "complexity": r.get("complexity", ""),
                "source": "v4_empirical",
                "notes": r.get("notes", ""),
            }

    # Exclude homographs / valid unigram words
    try:
        sys.path.insert(0, r'c:\gemini	urkspell')
        from tools.clean_benchmark_v1_homographs import EXPLICIT_HOMOGRAPHS
    except Exception:
        EXPLICIT_HOMOGRAPHS = set()

    tdk_miss_entries = {k: v for k, v in tdk_miss_entries.items() if k not in EXPLICIT_HOMOGRAPHS}

    # Merge Gold TDK misspelled rows
    gold_tdk_added = 0
    for r in gold_tdk_rows:
        inp = r["input"].strip()
        gold = r["gold"].strip()
        if inp and gold and inp != gold and " " not in inp and " " not in gold:
            key = normalize_turkish(inp)
            if key not in tdk_miss_entries:
                sl = cat_to_slice.get(r.get("category", ""), "empirical_real")
                tdk_miss_entries[key] = {
                    "slice": sl,
                    "input": inp,
                    "gold": gold,
                    "frequency_tier": "gold_v4",
                    "complexity": r.get("complexity", "stem"),
                    "source": f"gold_v4_{r.get('source', 'curated')}",
                    "notes": f"orig_category:{r.get('category', '')}",
                }
                gold_tdk_added += 1

    print(f"Unified TDK Misspelled: {len(tdk_miss_entries)} items (added {gold_tdk_added} from Gold TDK)")

    tdk_miss_list = list(tdk_miss_entries.values())
    tdk_miss_list.sort(key=lambda x: (x["slice"], normalize_turkish(x["input"])))
    for idx, item in enumerate(tdk_miss_list, 1):
        item["id"] = idx

    # 3. Misspelled Rows under Dil Derneği standard
    gold_dd_map = {normalize_turkish(r["input"]): r for r in gold_dd_rows}
    dd_miss_entries: Dict[str, dict] = {}
    dd_accepted_clean: List[dict] = []

    for key, item in tdk_miss_entries.items():
        if key in gold_dd_map:
            dd_row = gold_dd_map[key]
            dd_gold = dd_row["gold"].strip()
            dd_inp = dd_row["input"].strip()
            if dd_inp == dd_gold:
                # In DD standard, this circumflex word is accepted without circumflex
                dd_accepted_clean.append({
                    "input": dd_inp,
                    "gold": dd_gold,
                    "slice": "clean_control",
                    "frequency_tier": "gold_v4_dd_accepted",
                    "complexity": dd_row.get("complexity", "stem"),
                    "source": "gold_v4_dil_dernegi",
                    "notes": "dd_accepted_circumflex_variant",
                })
                continue
            else:
                copied = dict(item)
                copied["gold"] = dd_gold
                dd_miss_entries[key] = copied
        else:
            dd_miss_entries[key] = dict(item)

    print(f"Unified DD Misspelled: {len(dd_miss_entries)} items (DD accepts {len(dd_accepted_clean)} circumflex forms as clean)")

    dd_miss_list = list(dd_miss_entries.values())
    dd_miss_list.sort(key=lambda x: (x["slice"], normalize_turkish(x["input"])))
    for idx, item in enumerate(dd_miss_list, 1):
        item["id"] = idx

    # Write files
    clean_csv = OUT_DIR / "bench_v1_clean.csv"
    tdk_miss_csv = OUT_DIR / "bench_v1_misspelled_tdk.csv"
    dd_miss_csv = OUT_DIR / "bench_v1_misspelled_dd.csv"
    dd_clean_csv = OUT_DIR / "bench_v1_clean_dd_variants.csv"

    fieldnames_clean = ["id", "input", "gold", "slice", "frequency_tier", "complexity", "source", "notes"]
    fieldnames_miss = ["id", "slice", "input", "gold", "frequency_tier", "complexity", "source", "notes"]

    with open(clean_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames_clean, lineterminator="\n")
        writer.writeheader()
        writer.writerows(clean_list)

    with open(tdk_miss_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames_miss, lineterminator="\n")
        writer.writeheader()
        writer.writerows(tdk_miss_list)

    with open(dd_miss_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames_miss, lineterminator="\n")
        writer.writeheader()
        writer.writerows(dd_miss_list)

    with open(dd_clean_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames_clean, lineterminator="\n")
        writer.writeheader()
        writer.writerows(dd_accepted_clean)

    from collections import Counter
    tdk_slices = Counter(x["slice"] for x in tdk_miss_list)
    dd_slices = Counter(x["slice"] for x in dd_miss_list)

    manifest = {
        "version": "1.0",
        "name": "Turkspell Benchmark v1 (Unified Flagship)",
        "description": "Unified flagship benchmark combining empirical real-world typos, 6-axis linguistic slices, deep affixation, and official standards",
        "clean_count": len(clean_list),
        "misspelled_tdk_count": len(tdk_miss_list),
        "misspelled_dd_count": len(dd_miss_list),
        "dd_clean_variants_count": len(dd_accepted_clean),
        "tdk_slices": dict(tdk_slices),
        "dd_slices": dict(dd_slices),
        "sha256": {
            "bench_v1_clean.csv": sha256_file(clean_csv),
            "bench_v1_misspelled_tdk.csv": sha256_file(tdk_miss_csv),
            "bench_v1_misspelled_dd.csv": sha256_file(dd_miss_csv),
            "bench_v1_clean_dd_variants.csv": sha256_file(dd_clean_csv),
        }
    }

    manifest_path = OUT_DIR / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print("\nManifest written:")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(f"\nSuccessfully built Turkspell Benchmark v1 in: {OUT_DIR}")


if __name__ == "__main__":
    build_v1()
