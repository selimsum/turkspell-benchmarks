# -*- coding: utf-8 -*-
"""Synthetic V3 Benchmark Suite.

Evaluates dictionaries on the category-sliced synthetic error dataset:
  - corpus_real (OSCAR-derived errors)
  - keyboard (adjacent key typos)
  - diacritic (ASCII-collapsed typing)
  - phonetic (metathesis and sound shifts)
"""
import csv
from typing import Dict, List, Optional

from benchmark.config import DATASETS
from benchmark.runner import evaluate_spellchecker


class SyntheticV3Suite:
    name = "v3"
    display_name = "Turkspell Benchmark V3 (Sliced)"
    description = "Sliced synthetic benchmark (real corpus, keyboard, diacritic, phonetic)"

    def get_subsets(self, limit: Optional[int] = None) -> Dict[str, List[dict]]:
        clean_path = DATASETS["v3_clean"]
        miss_path = DATASETS["v3_misspelled"]

        rows = []
        if clean_path.exists():
            with open(clean_path, encoding="utf-8") as f:
                c_reader = csv.DictReader(f)
                for r in c_reader:
                    w = r.get("input", "").strip()
                    if w:
                        rows.append({"gold": w, "input": w, "slice": "clean_control"})

        if miss_path.exists():
            with open(miss_path, encoding="utf-8") as f:
                m_reader = csv.DictReader(f)
                for r in m_reader:
                    g = r.get("gold", "").strip()
                    i = r.get("input", "").strip()
                    if g and i:
                        rows.append({"gold": g, "input": i, "slice": r.get("slice", "misspelled")})

        if limit and limit > 0:
            rows = rows[:limit]

        return {"Turkspell Benchmark V3": rows}

    def run(
        self,
        dictionaries: Dict[str, str],
        limit: Optional[int] = None,
        sample_size: int = 1000,
        seed: int = 42
    ) -> Dict[str, Dict[str, dict]]:
        subsets = self.get_subsets(limit=limit)
        results = {}

        for subset_name, rows in subsets.items():
            results[subset_name] = {}
            for dict_name, dict_base in dictionaries.items():
                res = evaluate_spellchecker(
                    dict_base=dict_base,
                    rows=rows,
                    sample_size=sample_size,
                    seed=seed,
                    evaluate_suggestions=True
                )
                results[subset_name][dict_name] = res

        return results
