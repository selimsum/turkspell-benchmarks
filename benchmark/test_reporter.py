# -*- coding: utf-8 -*-
"""Tests for benchmark.reporter text report and failed words output."""
import tempfile
from pathlib import Path
from benchmark.reporter import (
    format_failed_words_section,
    format_markdown_table,
    format_results_table,
    save_text_report,
    write_drops_report,
)


def test_format_failed_words_section():
    drops = {
        "false_positives": ["kelime1", "kelime2"],
        "false_negatives": [("yanlis1", "dogru1")],
        "correction_drops": [("yanlis2", "dogru2", ["oneri1", "oneri2"])],
    }
    metrics = {
        "precision": 95.5,
        "recall": 90.0,
        "f1": 92.67,
        "top1": 80.0,
        "top3": 85.0,
        "top5": 85.0,
        "mrr": 0.825,
    }
    output = format_failed_words_section(
        dict_name="TestDict",
        subset_name="TestSubset",
        drops_data=drops,
        metrics=metrics,
    )
    assert "SUBSET:     TestSubset" in output
    assert "DICTIONARY: TestDict" in output
    assert "Metrics: Prec=95.50%" in output
    assert "False Positives (Clean words flagged as typos):       2" in output
    assert "False Negatives (Misspelled words accepted as valid): 1" in output
    assert "Suggestion Drops (Top-1 Gold Missing):                1" in output
    assert "  - 'kelime1'" in output
    assert "  - 'kelime2'" in output
    assert "Input: 'yanlis1' | Expected (Gold): 'dogru1'" in output
    assert "Input: 'yanlis2' | Expected: 'dogru2' | Suggestions: [oneri1, oneri2]" in output


def test_save_text_report_creates_file_and_latest():
    with tempfile.TemporaryDirectory() as tmpdir:
        out_dir = Path(tmpdir)
        dummy_results = {
            "Gold V4 (TDK-only)": {
                "Turkspell v0.6": {
                    "metrics": {
                        "precision": 98.0,
                        "recall": 92.0,
                        "f1": 94.9,
                        "top1": 75.0,
                        "top3": 82.0,
                        "top5": 82.0,
                        "mrr": 0.78,
                        "t_detection": 1.2,
                        "t_suggestion": 4.5,
                    },
                    "drops": {
                        "false_positives": ["hatali_temiz"],
                        "false_negatives": [("yanlis_girdi", "dogru_hedef")],
                        "correction_drops": [("typo_kelime", "gold_kelime", ["baska"])],
                    },
                }
            }
        }
        timestamp = "20260903_120000"
        report_path = save_text_report(
            all_results=dummy_results,
            suite_name="gold",
            output_dir=out_dir,
            timestamp=timestamp,
        )

        assert report_path.exists()
        assert report_path.name == "20260903_120000_gold_report.txt"

        latest_path = out_dir / "latest_report.txt"
        assert latest_path.exists()

        content = report_path.read_text(encoding="utf-8")
        assert "TURKSPELL BENCHMARK REPORT" in content
        assert "BENCHMARK RESULTS: GOLD V4 (TDK-ONLY)" in content
        assert "PART 2: FAILED WORDS BREAKDOWN" in content
        assert "hatali_temiz" in content
        assert "yanlis_girdi" in content
        assert "dogru_hedef" in content
        assert "typo_kelime" in content


def test_write_drops_report_with_metrics():
    with tempfile.TemporaryDirectory() as tmpdir:
        out_dir = Path(tmpdir)
        drops = {
            "false_positives": ["fp_word"],
            "false_negatives": [("fn_input", "fn_gold")],
            "correction_drops": [],
        }
        metrics = {
            "precision": 90.0,
            "recall": 80.0,
            "f1": 84.7,
            "top1": 70.0,
            "top3": 75.0,
            "top5": 75.0,
            "mrr": 0.72,
        }
        path = write_drops_report(
            dict_name="MyDict",
            suite_name="MySuite",
            drops_data=drops,
            metrics=metrics,
            output_dir=out_dir,
        )

        assert path.exists()
        content = path.read_text(encoding="utf-8")
        assert "TURKSPELL BENCHMARK DROPS REPORT" in content
        assert "Metrics:    Prec=90.00% | Rec=80.00% | F1=84.70%" in content
        assert "fp_word" in content
        assert "fn_input" in content
        assert "None (Perfect suggestion ranking!)" in content


def test_save_text_report_only_reports_turkspell_failures():
    with tempfile.TemporaryDirectory() as tmpdir:
        out_dir = Path(tmpdir)
        dummy_results = {
            "Gold V4 (TDK-only)": {
                "Turkspell v0.6 Gold (TDK)": {
                    "metrics": {
                        "precision": 99.0,
                        "recall": 95.0,
                        "f1": 97.0,
                        "top1": 80.0,
                        "top3": 85.0,
                        "top5": 85.0,
                        "mrr": 0.82,
                        "t_detection": 1.0,
                        "t_suggestion": 2.0,
                    },
                    "drops": {
                        "false_positives": ["turkspell_fp_word"],
                        "false_negatives": [("turkspell_fn_inp", "turkspell_fn_gold")],
                        "correction_drops": [],
                    },
                },
                "harunzafer": {
                    "metrics": {
                        "precision": 90.0,
                        "recall": 85.0,
                        "f1": 87.4,
                        "top1": 70.0,
                        "top3": 75.0,
                        "top5": 75.0,
                        "mrr": 0.72,
                        "t_detection": 1.5,
                        "t_suggestion": 3.0,
                    },
                    "drops": {
                        "false_positives": ["competitor_fp_word"],
                        "false_negatives": [("competitor_fn_inp", "competitor_fn_gold")],
                        "correction_drops": [],
                    },
                },
                "selimsum/hunspell-tr-moz": {
                    "metrics": {
                        "precision": 92.0,
                        "recall": 88.0,
                        "f1": 90.0,
                        "top1": 72.0,
                        "top3": 78.0,
                        "top5": 78.0,
                        "mrr": 0.74,
                        "t_detection": 1.4,
                        "t_suggestion": 2.8,
                    },
                    "drops": {
                        "false_positives": ["moz_fp_word"],
                        "false_negatives": [("moz_fn_inp", "moz_fn_gold")],
                        "correction_drops": [],
                    },
                },
            }
        }
        report_path = save_text_report(
            all_results=dummy_results,
            suite_name="gold",
            output_dir=out_dir,
            timestamp="20260904_test",
        )
        content = report_path.read_text(encoding="utf-8")

        # Part 1 comparison table must contain all dictionaries
        assert "Turkspell v0.6 Gold (TDK)" in content
        assert "harunzafer" in content
        assert "selimsum/hunspell-tr-moz" in content

        # Part 2 breakdown must ONLY contain Turkspell's drops
        assert "turkspell_fp_word" in content
        assert "turkspell_fn_inp" in content
        assert "competitor_fp_word" not in content
        assert "competitor_fn_inp" not in content
        assert "moz_fp_word" not in content
        assert "moz_fn_inp" not in content
        assert "DICTIONARY: harunzafer" not in content
        assert "DICTIONARY: selimsum/hunspell-tr-moz" not in content
        assert "DICTIONARY: Turkspell v0.6 Gold (TDK)" in content


def test_format_corpus_aggregate_tables():
    dummy_corpus = {
        "tdd-ai": {
            "metrics": {
                "precision": 94.5,
                "recall": 82.1,
                "f1": 87.86,
                "file_size_mb": 36.88,
                "t_detection": 4.2,
            }
        }
    }
    subset_name = "Corpus Coverage (Overall Multi-Domain Aggregate)"
    txt_table = format_results_table(dummy_corpus, subset_name)
    md_table = format_markdown_table(dummy_corpus, subset_name)

    assert "Token Cov (%)" in txt_table
    assert "Size (MB)" in txt_table
    assert "4.2" in txt_table
    assert "Token Coverage (%)" in md_table
    assert "36.88" in md_table

