# -*- coding: utf-8 -*-
"""Unit tests for Turkspell Benchmark V2 dataset and suite."""
import csv
import hashlib
import json
import pytest
from pathlib import Path

from benchmark import config
from benchmark.suites import get_suite
from benchmark.suites.turkspell_v2 import TurkspellBenchmarkV2Suite


def _sha256(path: Path) -> str:
    """Compute SHA-256 over file contents normalized to LF for cross-platform determinism."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        content = f.read()
    h.update(content.replace(b"\r\n", b"\n"))
    return h.hexdigest()


def test_v2_manifest_and_files_exist():
    """Verify all V2 dataset files exist and match manifest metadata."""
    manifest_path = config.DATASETS["v2_manifest"]
    assert manifest_path.exists(), f"Missing manifest at {manifest_path}"

    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)

    assert manifest["version"] == "2.0"
    assert manifest["clean_count"] == 10000
    assert manifest["misspelled_tdk_count"] == 13639
    assert manifest["misspelled_dd_count"] == 14952
    assert manifest["dd_clean_variants_count"] == 723

    # Check sha256 checksums
    for filename, expected_hash in manifest["sha256"].items():
        fpath = manifest_path.parent / filename
        assert fpath.exists(), f"Missing dataset file: {filename}"
        actual_hash = _sha256(fpath)
        assert actual_hash == expected_hash, f"SHA-256 mismatch for {filename}: expected {expected_hash}, got {actual_hash}"


def test_v2_clean_controls_integrity():
    """Verify clean controls have exactly 10,000 valid, non-empty, clean control rows."""
    clean_path = config.DATASETS["v2_clean"]
    with open(clean_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 10000
    required_cols = {"id", "input", "gold", "slice", "frequency_tier", "complexity", "source", "notes"}
    assert set(rows[0].keys()) == required_cols

    for r in rows:
        assert r["input"] == r["gold"], f"Clean row input != gold: {r['input']}"
        assert " " not in r["input"], f"Clean control contains space: {r['input']}"
        assert r["slice"] == "clean_control"
        assert len(r["input"].strip()) >= 2
        assert r["frequency_tier"] in {"tier1_high", "tier2_mid", "tier3_longtail"}


def test_v2_misspelled_tdk_slices():
    """Verify sanitized misspelled test cases and 7-slice distribution under TDK standard."""
    miss_path = config.DATASETS["v2_misspelled_tdk"]
    with open(miss_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 13639
    required_cols = {"id", "slice", "input", "gold", "frequency_tier", "complexity", "source", "notes"}
    assert set(rows[0].keys()) == required_cols

    slices = {}
    inputs_seen = set()
    for r in rows:
        inp = r["input"].strip()
        gold = r["gold"].strip()
        assert inp != gold, f"Misspelled row has inp == gold: {inp}"
        assert " " not in inp and " " not in gold, f"Compound expression with spaces detected: {inp} -> {gold}"
        assert inp not in inputs_seen, f"Duplicate misspelled input: {inp}"
        inputs_seen.add(inp)

        s = r["slice"]
        slices[s] = slices.get(s, 0) + 1

    expected_slices = {
        "empirical_real": 3468,
        "keyboard_levenshtein": 2632,
        "diacritic_ascii": 2197,
        "phonetic_speech": 1652,
        "morphophonological": 1710,
        "deep_affix": 987,
        "orthography_circumflex": 993,
    }
    assert slices == expected_slices, f"Slice distribution mismatch: {slices}"


def test_v2_suite_retrieval_and_subsets():
    """Verify suite retrieval, subset interleaving, and execution."""
    suite = get_suite("v2")
    assert isinstance(suite, TurkspellBenchmarkV2Suite)
    assert suite.name == "v2"
    assert "25,000" in suite.description

    subsets = suite.get_subsets(limit=20)
    assert "Turkspell Benchmark v2 (Flagship)" in subsets
    assert "Turkspell Benchmark v2 (Dual-Standard / DD)" in subsets

    flagship_sub = subsets["Turkspell Benchmark v2 (Flagship)"]
    assert len(flagship_sub) == 20
    # Interleaved: half clean, half misspelled
    clean_cnt = sum(1 for r in flagship_sub if r["input"] == r["gold"])
    miss_cnt = sum(1 for r in flagship_sub if r["input"] != r["gold"])
    assert clean_cnt == 10
    assert miss_cnt == 10

    dd_sub = subsets["Turkspell Benchmark v2 (Dual-Standard / DD)"]
    assert len(dd_sub) == 20
