# -*- coding: utf-8 -*-
"""Unit tests for benchmark.metrics."""
import pytest
from benchmark.metrics import (
    tlc,
    normalize_word,
    norm_space,
    is_suffix_stripped,
    compute_detection_metrics,
    compute_suggestion_metrics,
)


def test_tlc_turkish_characters():
    assert tlc("IŞIK") == "ışık"
    assert tlc("İSTANBUL") == "istanbul"
    assert tlc("IRMAK") == "ırmak"
    assert tlc("KİTAP") == "kitap"
    assert tlc("") == ""
    assert tlc(None) == ""


def test_normalize_word_nfc_and_apostrophes():
    # Apostrophe variants
    assert normalize_word("Ahmet’e") == "ahmet'e"
    assert normalize_word("Ali‘nin") == "ali'nin"
    assert normalize_word("İstanbul`da") == "istanbul'da"
    # Empty string
    assert normalize_word("") == ""
    assert normalize_word(None) == ""


def test_norm_space_collapses_whitespace():
    assert norm_space("  her   şey  ") == "her şey"
    assert norm_space("birkaç") == "birkaç"


def test_is_suffix_stripped():
    assert is_suffix_stripped("Ahmet'e", "Ahmet") is True
    assert is_suffix_stripped("Ahmet’e", "Ahmet") is True
    assert is_suffix_stripped("kitap", "kitap") is False
    assert is_suffix_stripped("Türkiye'de", "Türkiye") is True
    assert is_suffix_stripped("Türkiye'de", "Türki") is False


def test_compute_detection_metrics_regular():
    # 100 clean, 5 flagged as error (FP=5, TN=95)
    # 100 misspelled, 10 missed (FN=10, TP=90)
    m = compute_detection_metrics(
        total_clean=100,
        false_positives=5,
        total_misspelled=100,
        false_negatives=10,
    )
    # TP = 90, FP = 5 -> Prec = 90 / 95 = 94.7368%
    # TP = 90, FN = 10 -> Rec = 90 / 100 = 90.0%
    assert round(m["precision"], 2) == 94.74
    assert round(m["recall"], 2) == 90.00
    assert m["true_positives"] == 90
    assert m["true_negatives"] == 95
    assert m["false_positives"] == 5
    assert m["false_negatives"] == 10
    expected_f1 = (2 * m["precision"] * m["recall"]) / (m["precision"] + m["recall"])
    assert round(m["f1"], 2) == round(expected_f1, 2)


def test_compute_detection_metrics_zero_division():
    # All zero inputs
    m = compute_detection_metrics(0, 0, 0, 0)
    assert m["precision"] == 0.0
    assert m["recall"] == 0.0
    assert m["f1"] == 0.0


def test_compute_suggestion_metrics():
    # 3 triplets:
    # 1: gold in rank 1
    # 2: gold in rank 2
    # 3: gold not in top 5
    triplets = [
        ("ktap", "kitap", ["kitap", "kap"]),
        ("gözlk", "gözlük", ["gözlem", "gözlük", "gözcü"]),
        ("yanlş", "yanlış", ["yama", "yasa", "yol", "yaka", "yap"]),
    ]
    sug_m = compute_suggestion_metrics(triplets)
    # Total = 3
    # Top-1: 1 / 3 = 33.33%
    # Top-3: 2 / 3 = 66.67%
    # Top-5: 2 / 3 = 66.67%
    # MRR: (1/1 + 1/2 + 0) / 3 = 1.5 / 3 = 0.50
    assert round(sug_m["top1"], 2) == 33.33
    assert round(sug_m["top3"], 2) == 66.67
    assert round(sug_m["top5"], 2) == 66.67
    assert round(sug_m["mrr"], 3) == 0.500
    assert sug_m["evaluated_count"] == 3


def test_compute_suggestion_metrics_empty():
    sug_m = compute_suggestion_metrics([])
    assert sug_m["top1"] == 0.0
    assert sug_m["mrr"] == 0.0
    assert sug_m["evaluated_count"] == 0
