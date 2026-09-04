# -*- coding: utf-8 -*-
"""Circumflex (Şapka) Benchmark Suite.

Tests dictionary handling of Turkish circumflex vowels (â, î, û):
  - TDK Standard: strict circumflex on mandatory words and nisbet î.
  - Dil Derneği Standard: standardized nisbet î -> i, but preserving inceltici â/û.
Includes clean controls to measure false-positive degradation on correct words.
"""
from typing import Dict, List, Optional

from benchmark.config import DATASETS
from benchmark.runner import evaluate_spellchecker
from benchmark.suites.base import load_csv_pairs


class CircumflexSuite:
    name = "circumflex"
    display_name = "Circumflex (Şapka) Benchmark"
    description = "Circumflex evaluation comparing TDK Standard vs Dil Derneği Standard"

    def get_subsets(self, limit: Optional[int] = None) -> Dict[str, List[dict]]:
        return {
            "Circumflex (TDK Standard)": load_csv_pairs(DATASETS["circumflex_tdk"], limit=limit),
            "Circumflex (Dil Derneği Standard)": load_csv_pairs(DATASETS["circumflex_dd"], limit=limit),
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
