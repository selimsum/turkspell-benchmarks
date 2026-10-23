# -*- coding: utf-8 -*-
"""Deep Affixation / Agglutinative Morphology Stress Test Suite.

Evaluates spell checkers on complex multi-level agglutinative Turkish words
with chained inflectional and derivational suffixes.
"""
from typing import Dict, List, Optional

from benchmark.config import DATASETS
from benchmark.runner import evaluate_spellchecker
from benchmark.suites.base import load_csv_pairs


class DeepAffixSuite:
    name = "deep_affix"
    display_name = "Deep Affixation & Agglutination Stress Test"
    description = "Stress test on heavily agglutinated Turkish words with deep suffix chains"

    def get_subsets(self, limit: Optional[int] = None) -> Dict[str, List[dict]]:
        return {
            "Deep Affixation Stress Test": load_csv_pairs(DATASETS["curated_deep_affix"], limit=limit),
        }

    def run(
        self,
        dictionaries: Dict[str, str],
        limit: Optional[int] = None,
        sample_size: int = 1000,
        seed: int = 42,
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
                    evaluate_suggestions=True,
                )
                results[subset_name][dict_name] = res

        return results
