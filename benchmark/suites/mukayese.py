# -*- coding: utf-8 -*-
"""Mukayese Clean Benchmark Suite.

Evaluates spell checkers on the widely-cited academic Mukayese V1 and V2
test datasets, rigorously cleaned of foreign terms, conflicting labels,
and concatenation artifacts.
"""
from typing import Dict, List, Optional

from benchmark.config import DATASETS
from benchmark.runner import evaluate_spellchecker
from benchmark.suites.base import load_csv_pairs


class MukayeseSuite:
    name = "mukayese"
    display_name = "Mukayese Academic Suite (Clean & Orijinal)"
    description = "Academic real-world benchmark tests V1 & V2 (Clean & Orijinal)"

    def get_subsets(self, limit: Optional[int] = None) -> Dict[str, List[dict]]:
        return {
            "Mukayese V1 (Orijinal)": load_csv_pairs(DATASETS["mukayese_v1_original"], limit=limit),
            "Mukayese V1 (Clean)": load_csv_pairs(DATASETS["mukayese_v1_clean"], limit=limit),
            "Mukayese V2 (Orijinal)": load_csv_pairs(DATASETS["mukayese_v2_original"], limit=limit),
            "Mukayese V2 (Clean)": load_csv_pairs(DATASETS["mukayese_v2_clean"], limit=limit),
        }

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
