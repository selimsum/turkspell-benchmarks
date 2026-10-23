# -*- coding: utf-8 -*-
"""Unit tests for benchmark suites and dataset loaders."""
import tempfile
from pathlib import Path
import pytest

from benchmark.suites import SUITES, get_suite, list_suites
from benchmark.suites.base import load_csv_pairs
from benchmark.suites.corpus_coverage import clean_token, get_dict_file_size_mb
from benchmark.suites.circumflex import CircumflexSuite
from benchmark.suites.gold_v4 import GoldV4Suite
from benchmark.suites.mukayese import MukayeseSuite
from benchmark.suites.deep_affix import DeepAffixSuite


def test_list_and_get_suites():
    all_suites = list_suites()
    assert len(all_suites) >= 6
    keys = {s["key"] for s in all_suites}
    assert "v2" in keys
    assert "circumflex" in keys
    assert "mukayese" in keys
    assert "gold" in keys
    assert "corpus" in keys
    assert "deep_affix" in keys

    suite = get_suite("circumflex")
    assert isinstance(suite, CircumflexSuite)
    assert suite.name == "circumflex"

    with pytest.raises(KeyError):
        get_suite("non_existent_suite_name")


def test_load_csv_pairs_with_and_without_header():
    with tempfile.TemporaryDirectory() as tmpdir:
        # File with header
        f1 = Path(tmpdir) / "with_header.csv"
        f1.write_text("input,gold\nktap,kitap\nev,ev\n", encoding="utf-8")
        rows1 = load_csv_pairs(f1)
        assert len(rows1) == 2
        assert rows1[0]["input"] == "ktap"
        assert rows1[0]["gold"] == "kitap"

        # File without header
        f2 = Path(tmpdir) / "no_header.csv"
        f2.write_text("elma,elma\narmut,armud\n", encoding="utf-8")
        rows2 = load_csv_pairs(f2)
        assert len(rows2) == 2
        assert rows2[0]["gold"] == "elma"
        assert rows2[1]["gold"] == "armut"

        # Limit
        rows_limited = load_csv_pairs(f1, limit=1)
        assert len(rows_limited) == 1

        # FileNotFoundError
        with pytest.raises(FileNotFoundError):
            load_csv_pairs(Path(tmpdir) / "does_not_exist.csv")


def test_clean_token():
    assert clean_token("kitap,") == "kitap"
    assert clean_token('"Türkiye"') == "Türkiye"
    assert clean_token("12345") is None
    assert clean_token("...") is None
    assert clean_token("İstanbul!") == "İstanbul"


def test_circumflex_subsets():
    suite = CircumflexSuite()
    subsets = suite.get_subsets(limit=10)
    assert "Circumflex (TDK Standard)" in subsets
    assert "Circumflex (Dil Derneği Standard)" in subsets
    assert len(subsets["Circumflex (TDK Standard)"]) == 10
    assert len(subsets["Circumflex (Dil Derneği Standard)"]) == 10


def test_mukayese_subsets():
    suite = MukayeseSuite()
    subsets = suite.get_subsets(limit=10)
    assert "Mukayese V1 (Clean)" in subsets
    assert "Mukayese V2 (Clean)" in subsets
    assert len(subsets["Mukayese V1 (Clean)"]) == 10
    assert len(subsets["Mukayese V2 (Clean)"]) == 10


def test_gold_v4_subsets():
    suite = GoldV4Suite()
    subsets = suite.get_subsets(limit=10)
    assert "Gold V4 (TDK-only)" in subsets
    assert "Gold V4 (TDK + Dil Derneği)" in subsets
    assert len(subsets["Gold V4 (TDK-only)"]) == 10


def test_deep_affix_subsets():
    suite = DeepAffixSuite()
    subsets = suite.get_subsets(limit=10)
    assert "Deep Affixation Stress Test" in subsets
    sub = subsets["Deep Affixation Stress Test"]
    assert len(sub) == 10
    # Verify both clean and misspelled rows are sampled when limit is applied
    assert any(r["input"] == r["gold"] for r in sub)
    assert any(r["input"] != r["gold"] for r in sub)


def test_load_csv_pairs_filters_empty_gold_and_interleaves():
    with tempfile.TemporaryDirectory() as tmpdir:
        f = Path(tmpdir) / "mixed.csv"
        f.write_text(
            "input,gold,category\n"
            "junk1,,oov\n"
            "ktap,kitap,cat_a\n"
            "klm,kalem,cat_a\n"
            "dftr,defter,cat_b\n"
            "ev,ev,clean\n"
            "su,su,clean\n",
            encoding="utf-8",
        )
        all_rows = load_csv_pairs(f)
        # junk1 with empty gold must be filtered out
        assert len(all_rows) == 5
        assert all(r["gold"] and r["input"] for r in all_rows)

        # Limited sample must contain both clean and misspelled, and both categories
        lim_rows = load_csv_pairs(f, limit=4)
        assert len(lim_rows) == 4
        assert sum(1 for r in lim_rows if r["input"] == r["gold"]) == 2
        assert sum(1 for r in lim_rows if r["input"] != r["gold"]) == 2
        miss_cats = {r["category"] for r in lim_rows if r["input"] != r["gold"]}
        assert miss_cats == {"cat_a", "cat_b"}
