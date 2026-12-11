# -*- coding: utf-8 -*-
"""Turkspell Benchmark v3 (TURK-FIDELITY Flagship Suite).

Next-generation high-fidelity Turkish benchmark (100,000 tokens):
  - 50,000 zero-leakage verified clean control words
  - 50,000 authentic and balanced misspelled test pairs across 8 slices:
      * natural_human (17,500 pairs, 35%)
      * compound_segmentation (7,000 pairs, 14%)
      * morpho_agglutination (8,000 pairs, 16%)
      * orthography_circumflex (3,500 pairs, 7%)
      * phonological_confusable (6,500 pairs, 13%)
      * proper_apostrophe (4,000 pairs, 8%)
      * colloquial_spoken (2,000 pairs, 4%)
      * modern_lexicon (1,500 pairs, 3%)
  - 1,500 pseudo-word affix overgeneration traps for morphological security
  - Ergonomic metrics: Top-1/3/5, MRR, Keystroke Savings (KS%), Latency
  - Dual institutional standard support: TDK Standard vs Dil Derneği Standard
"""
import csv
import time
from typing import Dict, List, Optional

from benchmark.config import DATASETS
from benchmark.metrics import compute_overgeneration_security
from benchmark.runner import evaluate_spellchecker, run_hunspell_l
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


class TurkspellBenchmarkV3Suite:
    name = "v3"
    display_name = "Turkspell Benchmark v3 (TURK-FIDELITY)"
    description = (
        "High-fidelity flagship benchmark: 100,000 tokens, 8 balanced slices, "
        "zero-leakage independent curation, Keystroke Savings (KS%), and overgeneration traps"
    )

    def get_subsets(self, limit: Optional[int] = None) -> Dict[str, List[dict]]:
        clean_rows = _load_csv(DATASETS.get("v3_clean"))
        tdk_miss_rows = _load_csv(DATASETS.get("v3_misspelled_tdk"))
        dd_miss_rows = _load_csv(DATASETS.get("v3_misspelled_dd"))
        dd_clean_variants = []
        dd_variants_path = DATASETS.get("v3_clean_dd_variants")
        if dd_variants_path and dd_variants_path.exists():
            dd_clean_variants = _load_csv(dd_variants_path)

        overgen_rows = []
        overgen_path = DATASETS.get("v3_overgeneration")
        if overgen_path and overgen_path.exists():
            overgen_rows = _load_csv(overgen_path)

        # Flagship (TDK Standard: 50,000 clean + 50,000 misspelled)
        v3_flagship = _interleave(list(clean_rows), list(tdk_miss_rows), limit=limit)

        # Dual-Standard / Dil Derneği Standard (51,000 clean + 50,000 misspelled)
        dd_clean_all = list(clean_rows) + list(dd_clean_variants)
        v3_dd = _interleave(dd_clean_all, list(dd_miss_rows), limit=limit)

        subsets = {
            "Turkspell Benchmark v3 (Flagship TDK)": v3_flagship,
            "Turkspell Benchmark v3 (Dual-Standard / DD)": v3_dd,
        }

        if overgen_rows:
            limit_overgen = limit if limit and limit < len(overgen_rows) else len(overgen_rows)
            subsets["Turkspell Benchmark v3 (Affix Overgeneration Traps)"] = overgen_rows[:limit_overgen]

        return subsets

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
            is_overgen = "Overgeneration" in subset_name

            for dict_name, dict_base in dictionaries.items():
                if is_overgen:
                    # Negatively test pseudo-words (speller MUST flag them as unrecognized)
                    pseudo_words = [r["input"].strip() for r in rows if r.get("input")]
                    t0 = time.time()
                    unrec = run_hunspell_l(pseudo_words, dict_base)
                    t_det = time.time() - t0
                    rejected_count = len(unrec)  # correctly flagged as typos
                    total = len(pseudo_words)
                    sec_metrics = compute_overgeneration_security(total, rejected_count)
                    results[subset_name][dict_name] = {
                        "metrics": {
                            "precision": sec_metrics["security_rate"],
                            "recall": sec_metrics["security_rate"],
                            "f1": sec_metrics["security_rate"],
                            "top1": 0.0,
                            "top3": 0.0,
                            "top5": 0.0,
                            "mrr": 0.0,
                            "ks": 0.0,
                            "t_detection": t_det,
                            "t_suggestion": 0.0,
                            "total_clean": 0,
                            "total_misspelled": total,
                            "overgeneration_security": sec_metrics,
                        },
                        "drops": {
                            "false_positives": [],
                            "false_negatives": [(w, "<pseudo-word>") for w in pseudo_words if w not in unrec],
                            "correction_drops": [],
                        },
                    }
                else:
                    res = evaluate_spellchecker(
                        dict_base=dict_base,
                        rows=rows,
                        sample_size=sample_size,
                        seed=seed,
                        evaluate_suggestions=True,
                    )
                    results[subset_name][dict_name] = res

        return results
