# -*- coding: utf-8 -*-
"""Turkspell Benchmark v2 Suite.

Next-generation flagship benchmark (25,000 tokens) combining:
  - Empirical real-world typos (mined web pairs, Wikipedia diffs, and errata)
  - 7-axis balanced linguistic slices:
      * empirical_real (3,500 pairs)
      * keyboard_levenshtein (3,000 pairs)
      * diacritic_ascii (2,500 pairs)
      * phonetic_speech (2,000 pairs)
      * morphophonological (2,000 pairs)
      * deep_affix (1,000 pairs)
      * orthography_circumflex (1,000 pairs)
  - 10,000 stratified verified clean control words
  - Dual institutional standard evaluation:
      * TDK Standard (strict official orthography and circumflex rules)
      * Dual-Standard / Dil Derneği (tolerant of modern accepted variants)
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


class TurkspellBenchmarkV2Suite:
    name = "v2"
    display_name = "Turkspell Benchmark v2 (Flagship)"
    description = (
        "Next-generation flagship Turkish benchmark: 25,000 tokens, 7 balanced "
        "linguistic slices, zero-collision sanitization, and dual institutional standards"
    )

    def get_subsets(self, limit: Optional[int] = None) -> Dict[str, List[dict]]:
        clean_rows = _load_csv(DATASETS.get("v2_clean"))
        tdk_miss_rows = _load_csv(DATASETS.get("v2_misspelled_tdk"))
        dd_miss_rows = _load_csv(DATASETS.get("v2_misspelled_dd"))
        dd_clean_variants = []
        dd_variants_path = DATASETS.get("v2_clean_dd_variants")
        if dd_variants_path and dd_variants_path.exists():
            dd_clean_variants = _load_csv(dd_variants_path)

        # Flagship (TDK Standard: 10k clean controls + 15k misspelled pairs)
        v2_flagship = _interleave(list(clean_rows), list(tdk_miss_rows), limit=limit)

        # Dual-Standard / Dil Derneği Standard
        dd_clean_all = list(clean_rows) + list(dd_clean_variants)
        v2_dd = _interleave(dd_clean_all, list(dd_miss_rows), limit=limit)

        return {
            "Turkspell Benchmark v2 (Flagship)": v2_flagship,
            "Turkspell Benchmark v2 (Dual-Standard / DD)": v2_dd,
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
