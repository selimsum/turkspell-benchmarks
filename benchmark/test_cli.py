# -*- coding: utf-8 -*-
"""Unit tests for benchmark.cli."""
import pytest
from benchmark.cli import build_parser, resolve_dictionaries
from benchmark.win_spell import WINSPELL_DISPLAY_NAME, is_winspell_supported


def test_build_parser_defaults():
    parser = build_parser()
    args = parser.parse_args([])
    assert args.suite is None
    assert args.dict is None
    assert args.limit is None
    assert args.sample_size == 1000
    assert args.format == "table"


def test_build_parser_options():
    parser = build_parser()
    args = parser.parse_args(["--suite", "v2", "--dict", "turkspell", "--limit", "50", "--format", "markdown"])
    assert args.suite == "v2"
    assert args.dict == "turkspell"
    assert args.limit == 50
    assert args.format == "markdown"


def test_resolve_dictionaries_turkspell():
    dicts = resolve_dictionaries("turkspell", interactive=False)
    assert len(dicts) >= 1
    assert any("Turkspell" in k for k in dicts)


def test_resolve_dictionaries_all():
    dicts = resolve_dictionaries("all", interactive=False)
    assert len(dicts) >= 4  # turkspell + competitor dictionaries


def test_resolve_dictionaries_competitors():
    dicts = resolve_dictionaries("competitors", interactive=False)
    assert len(dicts) >= 1


def test_resolve_dictionaries_unknown_raises():
    with pytest.raises(ValueError):
        resolve_dictionaries("non_existent_dict_name_12345", interactive=False)


def test_resolve_dictionaries_comma_separated():
    dicts = resolve_dictionaries("turkspell,tdd-ai", interactive=False)
    assert any("Turkspell" in k for k in dicts)
    assert "tdd-ai" in dicts


def test_resolve_dictionaries_comma_empty_raises():
    with pytest.raises(ValueError):
        resolve_dictionaries(" , ", interactive=False)


@pytest.mark.skipif(
    not is_winspell_supported("tr-TR"),
    reason="Windows tr-TR spell checker unavailable",
)
def test_resolve_dictionaries_winspell():
    dicts = resolve_dictionaries("turkspell,winspell", interactive=False)
    assert any("Turkspell" in k for k in dicts)
    assert dicts.get(WINSPELL_DISPLAY_NAME) == "winspell://tr-TR"
