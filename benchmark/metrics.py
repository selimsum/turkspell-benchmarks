# -*- coding: utf-8 -*-
"""Standardized linguistic metrics for Turkish spell checking evaluation.

Covers:
  - Robust case-folding & unicode normalization for Turkish (İ/i, I/ı, combining characters).
  - Suffix-stripped row detection.
  - Error Detection: Precision, Recall, F1, True/False Positives & Negatives.
  - Error Correction / Suggestion: Top-1, Top-3, Top-5 accuracy, Mean Reciprocal Rank (MRR).
"""
import unicodedata
from typing import Dict, List, Set, Tuple


def tlc(s: str) -> str:
    """Turkish-aware lowercasing (I -> ı, İ -> i)."""
    if not s:
        return ""
    return s.replace("I", "ı").replace("İ", "i").lower()


def normalize_word(s: str) -> str:
    """Normalize word to NFC, normalize apostrophes, and Turkish-lowercase."""
    if not s:
        return ""
    s = unicodedata.normalize("NFC", s.strip())
    # Standardize apostrophes
    s = s.replace("\u2018", "'").replace("\u2019", "'").replace("`", "'")
    # Remove stray combining dot above
    s = s.replace("\u0307", "")
    return tlc(s)


def norm_space(s: str) -> str:
    """Normalize word and collapse spaces for phrase suggestions ('hersey' -> 'her şey')."""
    return " ".join(normalize_word(s).split())


def is_suffix_stripped(gold: str, inp: str) -> bool:
    """Return True if inp is an apostrophe-stripped base form of gold (e.g. 'Ahmet' vs 'Ahmet'e')."""
    for apos in ("'", "\u2019"):
        if apos in gold:
            parts = gold.split(apos, 1)
            if inp == parts[0]:
                return True
    return False


def compute_detection_metrics(
    total_clean: int,
    false_positives: int,
    total_misspelled: int,
    false_negatives: int
) -> Dict[str, float]:
    """Calculate error detection Precision, Recall, and F1 score."""
    true_positives = total_misspelled - false_negatives
    true_negatives = total_clean - false_positives

    precision = (
        (true_positives / (true_positives + false_positives))
        if (true_positives + false_positives) > 0
        else 0.0
    )
    recall = (
        (true_positives / (true_positives + false_negatives))
        if (true_positives + false_negatives) > 0
        else 0.0
    )
    f1 = (
        (2 * precision * recall / (precision + recall))
        if (precision + recall) > 0
        else 0.0
    )

    return {
        "precision": precision * 100.0,
        "recall": recall * 100.0,
        "f1": f1 * 100.0,
        "true_positives": true_positives,
        "false_positives": false_positives,
        "true_negatives": true_negatives,
        "false_negatives": false_negatives,
    }


def compute_suggestion_metrics(
    suggestion_results: List[Tuple[str, str, List[str]]]
) -> Dict[str, float]:
    """Calculate Top-1, Top-3, Top-5 accuracy and MRR for a list of (input, gold, suggestions)."""
    if not suggestion_results:
        return {
            "top1": 0.0,
            "top3": 0.0,
            "top5": 0.0,
            "mrr": 0.0,
            "evaluated_count": 0,
        }

    top1 = 0
    top3 = 0
    top5 = 0
    reciprocal_ranks = []

    for inp, gold, sugs in suggestion_results:
        gold_norm = norm_space(gold)
        norm_sugs = [norm_space(s) for s in sugs]

        rank = 0
        for i, s in enumerate(norm_sugs):
            if s == gold_norm:
                rank = i + 1
                break

        if rank == 1:
            top1 += 1
        if 1 <= rank <= 3:
            top3 += 1
        if 1 <= rank <= 5:
            top5 += 1

        reciprocal_ranks.append(1.0 / rank if rank > 0 else 0.0)

    total = len(suggestion_results)
    mrr = sum(reciprocal_ranks) / total if total > 0 else 0.0

    return {
        "top1": (top1 / total) * 100.0,
        "top3": (top3 / total) * 100.0,
        "top5": (top5 / total) * 100.0,
        "mrr": mrr,
        "evaluated_count": total,
    }
