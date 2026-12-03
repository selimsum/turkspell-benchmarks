# -*- coding: utf-8 -*-
"""Proper Nouns and Apostrophe Inflection Benchmark Suite.

Evaluates spell checkers on proper nouns, apostrophe inflections,
TDK unhyphenated plural/derivational rules (Türkler, İstanbullu, Türkçe),
proper name capitalization, and orthography.
"""
from typing import Dict, List, Optional

from benchmark.config import DATASETS
from benchmark.runner import evaluate_spellchecker
from benchmark.suites.base import load_csv_pairs, _round_robin_by_group


def _balance_subset(clean_rows: List[dict], miss_rows: List[dict], limit: Optional[int] = None) -> List[dict]:
    """Interleave clean controls and misspelled test rows for balanced evaluation."""
    if not miss_rows:
        return clean_rows[:limit] if limit else clean_rows
    if not clean_rows:
        return miss_rows[:limit] if limit else miss_rows

    if limit and limit > 0:
        half = max(1, limit // 2)
        c_sub = _round_robin_by_group(clean_rows, min(half, len(clean_rows)))
        m_sub = _round_robin_by_group(miss_rows, limit - len(c_sub))
        combined = []
        for idx in range(max(len(c_sub), len(m_sub))):
            if idx < len(c_sub):
                combined.append(c_sub[idx])
            if idx < len(m_sub):
                combined.append(m_sub[idx])
        return combined[:limit]

    # Full balanced set
    combined = []
    max_len = max(len(clean_rows), len(miss_rows))
    for idx in range(max_len):
        if idx < len(clean_rows):
            combined.append(clean_rows[idx])
        if idx < len(miss_rows):
            combined.append(miss_rows[idx])
    return combined


class ProperNounsSuite:
    name = "proper_nouns"
    display_name = "Proper Nouns & Apostrophe Inflection"
    description = "Tests proper nouns, apostrophe rules, and TDK unhyphenated plural/derivational traps"

    def get_subsets(self, limit: Optional[int] = None) -> Dict[str, List[dict]]:
        dataset_path = DATASETS["proper_nouns"]
        all_rows = load_csv_pairs(dataset_path, limit=limit)

        raw_rows = load_csv_pairs(dataset_path)
        all_clean = [r for r in raw_rows if r["gold"] == r["input"]]

        missing_apostrophe = [r for r in raw_rows if r.get("slice") == "misspelled_missing_apostrophe"]
        false_apostrophe_traps = [r for r in raw_rows if r.get("slice") == "misspelled_false_apostrophe_trap"]
        lowercase_traps = [r for r in raw_rows if r.get("slice") == "misspelled_improper_lowercase"]
        voicing_traps = [r for r in raw_rows if r.get("slice") == "misspelled_voicing_orthography"]

        return {
            "Proper Nouns & Apostrophe (Combined)": all_rows,
            "Missing Apostrophe Errors": _balance_subset(all_clean, missing_apostrophe, limit=limit),
            "False Apostrophe Traps (TDK Rules)": _balance_subset(all_clean, false_apostrophe_traps, limit=limit),
            "Lowercase Named Entity Traps": _balance_subset(all_clean, lowercase_traps, limit=limit),
            "Consonant Voicing Orthography": _balance_subset(all_clean, voicing_traps, limit=limit),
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
