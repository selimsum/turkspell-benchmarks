# -*- coding: utf-8 -*-
"""Turkspell Benchmark v1 Suite.

Unified flagship benchmark combining:
  - Empirical real-world typos (mined web pairs and Wikipedia typos)
  - 6-axis linguistic error slices (keyboard Levenshtein, diacritic ASCII,
    phonetic speech elisions, morphophonology, circumflex/orthography)
  - Deep agglutinative morphology stress testing
  - Dual institutional standard evaluation:
      * TDK Standard (official TDK circumflexes & orthography)
      * Dual-Standard / Dil Derneği (tolerant of colloquial/DD conventions)
"""
import csv
from typing import Dict, List, Optional

from benchmark.config import DATASETS
from benchmark.runner import evaluate_spellchecker
from benchmark.suites.base import _round_robin_by_group


def _load_csv(path) -> List[dict]:
    if not path or not path.exists():
        raise FileNotFoundError(f"Benchmark dataset not found: {path}")
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _resolve_v1_or_v2(v1_key: str, v2_key: str):
    p1 = DATASETS.get(v1_key)
    if p1 and p1.exists():
        return p1
    return DATASETS.get(v2_key)


def _interleave(clean_rows: List[dict], miss_rows: List[dict], limit: Optional[int] = None) -> List[dict]:
    if limit and limit > 0:
        half = limit // 2
        clean_rows = _round_robin_by_group(clean_rows, half)
        miss_rows = _round_robin_by_group(miss_rows, limit - len(clean_rows))

    combined = []
    max_len = max(len(clean_rows), len(miss_rows))
    for i in range(max_len):
        if i < len(clean_rows):
            combined.append(clean_rows[i])
        if i < len(miss_rows):
            combined.append(miss_rows[i])
    return combined


class TurkspellBenchmarkV1Suite:
    name = "v1"
    display_name = "Turkspell Benchmark v1 (Unified Flagship)"
    description = (
        "Unified flagship benchmark combining empirical real-world typos, "
        "6-axis linguistic slices, deep affixation, and official standards"
    )

    def get_subsets(self, limit: Optional[int] = None) -> Dict[str, List[dict]]:
        clean_rows_base = _load_csv(_resolve_v1_or_v2("v1_clean", "v2_clean"))
        tdk_miss_rows = _load_csv(_resolve_v1_or_v2("v1_misspelled_tdk", "v2_misspelled_tdk"))
        dd_miss_rows = _load_csv(_resolve_v1_or_v2("v1_misspelled_dd", "v2_misspelled_dd"))
        dd_variants_path = _resolve_v1_or_v2("v1_clean_dd_variants", "v2_clean_dd_variants")
        dd_clean_variants = _load_csv(dd_variants_path) if dd_variants_path and dd_variants_path.exists() else []

        # Subset 1: TDK Standard
        tdk_combined = _interleave(list(clean_rows_base), list(tdk_miss_rows), limit=limit)

        # Subset 2: Dual-Standard / Dil Derneği (adds circumflex words accepted as clean)
        dd_clean_all = list(clean_rows_base) + list(dd_clean_variants)
        dd_combined = _interleave(dd_clean_all, list(dd_miss_rows), limit=limit)

        return {
            "Turkspell Benchmark v1 (TDK Standard)": tdk_combined,
            "Turkspell Benchmark v1 (Dual-Standard / DD)": dd_combined,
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
