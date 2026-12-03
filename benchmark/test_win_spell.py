# -*- coding: utf-8 -*-
"""Unit and integration tests for benchmark/win_spell.py and runner dispatch."""
from unittest.mock import patch
import pytest

from benchmark.runner import (
    evaluate_spellchecker,
    run_hunspell_a_chunk,
    run_hunspell_a_parallel,
    run_hunspell_l,
)
from benchmark.suites.corpus_coverage import get_dict_file_size_mb
from benchmark.win_spell import (
    DEFAULT_WINSPELL_LANG,
    is_winspell_supported,
    is_winspell_target,
    parse_winspell_lang,
    run_winspell_check,
    run_winspell_suggest,
)


def test_winspell_uri_helpers():
    assert is_winspell_target("winspell://tr-TR") is True
    assert is_winspell_target("WINSPELL://en-US") is True
    assert is_winspell_target("external_dictionaries/tdd-ai/tr") is False
    assert is_winspell_target("") is False

    assert parse_winspell_lang("winspell://tr-TR") == "tr-TR"
    assert parse_winspell_lang("winspell://en-US/") == "en-US"
    assert parse_winspell_lang("winspell://") == DEFAULT_WINSPELL_LANG
    assert parse_winspell_lang("not-a-uri") == DEFAULT_WINSPELL_LANG


def test_get_dict_file_size_mb_winspell():
    assert get_dict_file_size_mb("winspell://tr-TR") == 0.0


def test_runner_dispatches_to_winspell():
    with patch("benchmark.runner.run_winspell_check", return_value={"ktap"}) as mock_chk:
        res = run_hunspell_l(["kitap", "ktap"], "winspell://tr-TR")
        mock_chk.assert_called_once_with(["kitap", "ktap"], lang="tr-TR")
        assert res == {"ktap"}

    with patch("benchmark.runner.run_winspell_suggest", return_value={"ktap": ["kitap"]}) as mock_sug:
        res_chunk = run_hunspell_a_chunk(["ktap"], "winspell://tr-TR")
        mock_sug.assert_called_once_with(["ktap"], lang="tr-TR", max_workers=1)
        assert res_chunk == {"ktap": ["kitap"]}

    with patch("benchmark.runner.run_winspell_suggest", return_value={"ktap": ["kitap"]}) as mock_par:
        res_par = run_hunspell_a_parallel(["ktap"], "winspell://tr-TR", chunk_size=200, max_workers=4)
        mock_par.assert_called_once_with(["ktap"], lang="tr-TR", chunk_size=100, max_workers=4)
        assert res_par == {"ktap": ["kitap"]}


@pytest.mark.skipif(
    not is_winspell_supported("tr-TR"),
    reason="Windows tr-TR spell checker unavailable",
)
def test_winspell_live_check_and_suggest():
    flagged = run_winspell_check(["merhaba", "merhba", "kitaplarımızdan", "gelyorum"], lang="tr-TR")
    assert "merhba" in flagged
    assert "gelyorum" in flagged
    assert "merhaba" not in flagged
    assert "kitaplarımızdan" not in flagged

    sugs = run_winspell_suggest(["merhaba", "merhba", "daha iyii"], lang="tr-TR")
    assert sugs["merhaba"] == []
    assert "merhaba" in sugs["merhba"]
    assert "daha iyi" in sugs["daha iyii"]


@pytest.mark.skipif(
    not is_winspell_supported("tr-TR"),
    reason="Windows tr-TR spell checker unavailable",
)
def test_winspell_evaluate_spellchecker_smoke():
    rows = [
        {"input": "merhaba", "gold": "merhaba", "slice": "clean"},
        {"input": "kitaplarımızdan", "gold": "kitaplarımızdan", "slice": "clean"},
        {"input": "merhba", "gold": "merhaba", "slice": "typo"},
        {"input": "geliyrum", "gold": "geliyorum", "slice": "typo"},
    ]
    res = evaluate_spellchecker("winspell://tr-TR", rows, sample_size=10, seed=42)
    m = res["metrics"]
    assert m["precision"] == 100.0
    assert m["recall"] == 100.0
    assert m["top1"] > 0.0
