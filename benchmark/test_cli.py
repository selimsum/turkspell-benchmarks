# -*- coding: utf-8 -*-
"""Unit tests for benchmark.cli and tools.fetch_dictionaries."""
import pytest
from benchmark import config as config_mod
from benchmark.cli import build_parser, resolve_dictionaries
from benchmark.win_spell import WINSPELL_DISPLAY_NAME, is_winspell_supported
from tools import fetch_dictionaries


@pytest.fixture
def mock_turkspell_repo(tmp_path, monkeypatch):
    repo_dir = tmp_path / "turkspell"
    dist_dir = repo_dir / "dist" / "turkspell-universal"
    dist_dir.mkdir(parents=True)
    (dist_dir / "tr.aff").write_text("SET UTF-8\n", encoding="utf-8")
    (dist_dir / "tr.dic").write_text("1\nkitap\n", encoding="utf-8")
    monkeypatch.setenv("TURKSPELL_REPO", str(repo_dir))
    return repo_dir


@pytest.fixture
def mock_external_dicts(tmp_path, monkeypatch):
    ext_dir = tmp_path / "external_dictionaries"
    for folder, stem in [
        ("harunzafer", "tr_TR"),
        ("selimsum", "tr"),
        ("tdd-ai", "tr_TR"),
        ("vdemir", "tr_TR"),
    ]:
        d = ext_dir / folder
        d.mkdir(parents=True)
        (d / f"{stem}.aff").write_text("SET UTF-8\n", encoding="utf-8")
        (d / f"{stem}.dic").write_text("1\nkitap\n", encoding="utf-8")
    monkeypatch.setattr(config_mod, "EXTERNAL_DICTS_DIR", ext_dir)
    return ext_dir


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


def test_resolve_dictionaries_all(mock_external_dicts):
    dicts = resolve_dictionaries("all", interactive=False)
    assert len(dicts) >= 4


def test_resolve_dictionaries_competitors(mock_external_dicts):
    dicts = resolve_dictionaries("competitors", interactive=False)
    assert len(dicts) >= 4
    assert "tdd-ai" in dicts


def test_resolve_dictionaries_empty_competitors_raises(tmp_path, monkeypatch):
    empty_ext = tmp_path / "empty_ext"
    empty_ext.mkdir()
    monkeypatch.setattr(config_mod, "EXTERNAL_DICTS_DIR", empty_ext)
    monkeypatch.setattr(config_mod, "get_system_spellcheckers", lambda: {})
    with pytest.raises(ValueError, match="fetch_dictionaries.py"):
        resolve_dictionaries("competitors", interactive=False)


def test_resolve_dictionaries_unknown_raises():
    with pytest.raises(ValueError):
        resolve_dictionaries("non_existent_dict_name_12345", interactive=False)


def test_resolve_dictionaries_comma_separated(mock_turkspell_repo, mock_external_dicts):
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


def test_resolve_dictionaries_missing_turkspell_fallback_and_error(tmp_path, monkeypatch, mock_external_dicts):
    monkeypatch.setenv("TURKSPELL_REPO", str(tmp_path / "does_not_exist"))

    fallback = resolve_dictionaries(None, interactive=False)
    assert "tdd-ai" in fallback

    with pytest.raises(ValueError, match="TURKSPELL_REPO"):
        resolve_dictionaries("turkspell", interactive=False)


def test_fetch_dictionaries_registry_and_parser():
    assert set(fetch_dictionaries.DICTIONARIES.keys()) == {"harunzafer", "selimsum", "tdd-ai", "vdemir"}
    for key, spec in fetch_dictionaries.DICTIONARIES.items():
        assert spec["repo"].startswith("https://github.com/")
        assert spec["license"]
        assert any(fn.endswith(".aff") for fn in spec["files"])
        assert any(fn.endswith(".dic") for fn in spec["files"])
        assert "LICENSE" in spec["files"]
        for url in spec["files"].values():
            assert url.startswith("https://")

    parser = fetch_dictionaries.build_parser()
    args = parser.parse_args([])
    assert args.targets == []
    assert args.list is False
    assert args.force is False

    args_list = parser.parse_args(["--list"])
    assert args_list.list is True

    args_one = parser.parse_args(["tdd-ai"])
    assert args_one.targets == ["tdd-ai"]

    with pytest.raises(SystemExit):
        fetch_dictionaries.main(["nonexistent_dict_key"])


@pytest.mark.skipif(
    not is_winspell_supported("tr-TR"),
    reason="Windows tr-TR spell checker unavailable",
)
def test_resolve_dictionaries_winspell(mock_turkspell_repo):
    dicts = resolve_dictionaries("turkspell,winspell", interactive=False)
    assert any("Turkspell" in k for k in dicts)
    assert dicts.get(WINSPELL_DISPLAY_NAME) == "winspell://tr-TR"
