# -*- coding: utf-8 -*-
"""Abbreviations and Sentence Boundary Benchmark Suite (trseg-41 & TDK Standard).

Evaluates spell checkers on dotted abbreviations (vb., Dr., Prof.),
acronym punctuation rules (TBMM vs T.B.M.M.), abbreviation suffix rules (yy.da vs yy.'da),
and sentence-start capitalization boundary controls.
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

    combined = []
    max_len = max(len(clean_rows), len(miss_rows))
    for idx in range(max_len):
        if idx < len(clean_rows):
            combined.append(clean_rows[idx])
        if idx < len(miss_rows):
            combined.append(miss_rows[idx])
    return combined


class AbbreviationsSuite:
    name = "abbreviations"
    display_name = "Abbreviations & Sentence Boundaries (trseg-41)"
    description = "Tests dotted abbreviations, acronyms, suffix rules (yy.da vs yy.'da), and sentence boundary casing"

    def get_subsets(self, limit: Optional[int] = None) -> Dict[str, List[dict]]:
        dataset_path = DATASETS["abbreviations"]
        all_rows = load_csv_pairs(dataset_path, limit=limit)

        raw_rows = load_csv_pairs(dataset_path)
        all_clean = [r for r in raw_rows if r["gold"] == r["input"]]

        dotted_clean = [r for r in all_clean if r.get("slice") == "clean_dotted_abbrev"]
        dotted_miss = [r for r in raw_rows if r.get("slice") in ("misspelled_missing_dot", "misspelled_abbrev_casing")]

        acronym_clean = [r for r in all_clean if r.get("slice") == "clean_acronyms"]
        acronym_miss = [r for r in raw_rows if r.get("slice") in ("misspelled_acronym_internal_dots", "misspelled_acronym_casing")]

        suffix_clean = [r for r in all_clean if r.get("slice") == "clean_abbrev_inflections"]
        suffix_miss = [r for r in raw_rows if r.get("slice") == "misspelled_abbrev_apostrophe_trap"]

        sentence_clean = [r for r in all_clean if r.get("slice") == "clean_sentence_start_casing"]
        sentence_miss = [r for r in raw_rows if r.get("slice") == "misspelled_sentence_boundary_casing"]

        return {
            "Abbreviations & Boundaries (Combined)": all_rows,
            "Dotted Abbreviations (vb., Dr., Prof.)": _balance_subset(dotted_clean or all_clean, dotted_miss, limit=limit),
            "Acronym Punctuation (TBMM vs T.B.M.M.)": _balance_subset(acronym_clean or all_clean, acronym_miss, limit=limit),
            "Abbreviation Suffix Traps (yy.da vs yy.'da)": _balance_subset(suffix_clean or all_clean, suffix_miss, limit=limit),
            "Sentence Boundary Casing Controls": _balance_subset(sentence_clean or all_clean, sentence_miss, limit=limit),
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
