# -*- coding: utf-8 -*-
"""Unit tests for benchmark.cli."""
import pytest
from benchmark.cli import build_parser, resolve_dictionaries
from benchmark.win_spell import WINSPELL_DISPLAY_NAME, is_winspell_supported


@pytest.fixture
def mock_turkspell_repo(tmp_path, monkeypatch):
    repo_dir = tmp_path / "turkspell"
    dist_dir = repo_dir / "dist" / "turkspell-universal"
    dist_dir.mkdir(parents=True)
    (dist_dir / "tr.aff").write_text("SET UTF-8\n", encoding="utf-8")
    (dist_dir / "tr.dic").write_text("1\nkitap\n", encoding="utf-8")
    monkeypatch.setenv("TURKSPELL_REPO", str(repo_dir))
    return repo_dir


def test_build_parser_defaults():
    parser = build_parser()
    args = parser.parse_args([])
    assert args.suite is None
    assert args.dict is None
    assert args.turkspell_repo is None
    assert args.limit is None
    assert args.sample_size == 1000
    assert args.format == "table"


def test_build_parser_options():
    parser = build_parser()
    args = parser.parse_args([
        "--suite", "v3",
        "--dict", "turkspell",
        "--turkspell-repo", "/tmp/ts",
        "--limit", "50",
        "--format", "markdown",
    ])
    assert args.suite == "v3"
    assert args.dict == "turkspell"
    assert args.turkspell_repo == "/tmp/ts"
    assert args.limit == 50
    assert args.format == "markdown"


def test_resolve_dictionaries_turkspell(mock_turkspell_repo):
    dicts = resolve_dictionaries("turkspell", interactive=False)
    assert len(dicts) >= 1
    assert any("Turkspell" in k for k in dicts)


def test_resolve_dictionaries_all():
    dicts = resolve_dictionaries("all", interactive=False)
    assert len(dicts) >= 4  # bundled competitor dictionaries


def test_resolve_dictionaries_competitors():
    dicts = resolve_dictionaries("competitors", interactive=False)
    assert len(dicts) >= 1


def test_resolve_dictionaries_unknown_raises():
    with pytest.raises(ValueError):
        resolve_dictionaries("non_existent_dict_name_12345", interactive=False)


def test_resolve_dictionaries_comma_separated(mock_turkspell_repo):
    dicts = resolve_dictionaries("turkspell,tdd-ai", interactive=False)
    assert any("Turkspell" in k for k in dicts)
    assert "tdd-ai" in dicts


def test_resolve_dictionaries_comma_empty_raises():
    with pytest.raises(ValueError):
        resolve_dictionaries(" , ", interactive=False)


def test_resolve_dictionaries_custom_dic_and_dir(tmp_path):
    custom_dir = tmp_path / "my_dict"
    custom_dir.mkdir()
    dic_path = custom_dir / "tr_custom.dic"
    aff_path = custom_dir / "tr_custom.aff"
    dic_path.write_text("1\nkitap\n", encoding="utf-8")
    aff_path.write_text("SET UTF-8\n", encoding="utf-8")

    by_file = resolve_dictionaries(str(dic_path), interactive=False)
    assert "tr_custom" in by_file
    assert by_file["tr_custom"] == str((custom_dir / "tr_custom").resolve())

    by_dir = resolve_dictionaries(str(custom_dir), interactive=False)
    assert "my_dict" in by_dir
    assert by_dir["my_dict"] == str((custom_dir / "tr_custom").resolve())


def test_resolve_dictionaries_missing_turkspell_fallback_and_error(tmp_path, monkeypatch):
    monkeypatch.setenv("TURKSPELL_REPO", str(tmp_path / "does_not_exist"))

    fallback = resolve_dictionaries(None, interactive=False)
    assert "tdd-ai" in fallback

    with pytest.raises(ValueError, match="TURKSPELL_REPO"):
        resolve_dictionaries("turkspell", interactive=False)


@pytest.mark.skipif(
    not is_winspell_supported("tr-TR"),
    reason="Windows tr-TR spell checker unavailable",
)
def test_resolve_dictionaries_winspell(mock_turkspell_repo):
    dicts = resolve_dictionaries("turkspell,winspell", interactive=False)
    assert any("Turkspell" in k for k in dicts)
    assert dicts.get(WINSPELL_DISPLAY_NAME) == "winspell://tr-TR"
