# -*- coding: utf-8 -*-
"""Gold V4 Benchmark Suite.

Evaluates dictionaries on the modern official Turkspell V4 benchmarks:
  - TDK-only standard (catches standard academic and literary errors)
  - TDK + Dil Derneği standard (evaluates dual-standard coverage)
"""
from typing import Dict, List, Optional

from benchmark.config import DATASETS
from benchmark.runner import evaluate_spellchecker
from benchmark.suites.base import load_csv_pairs


class GoldV4Suite:
    name = "gold"
    display_name = "Official Turkspell Gold V4"
    description = "Official synthetic & morphological benchmark V4 (TDK-only & TDK+DD)"

    def get_subsets(self, limit: Optional[int] = None) -> Dict[str, List[dict]]:
        return {
            "Gold V4 (TDK-only)": load_csv_pairs(DATASETS["gold_v4_tdk_only"], limit=limit),
            "Gold V4 (TDK + Dil Derneği)": load_csv_pairs(DATASETS["gold_v4_tdk_dd"], limit=limit),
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
