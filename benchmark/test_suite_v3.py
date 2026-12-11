# -*- coding: utf-8 -*-
"""Unit tests for Turkspell Benchmark V3 (TURK-FIDELITY) dataset and suite."""
import csv
import hashlib
import json
from unittest.mock import patch
import pytest
from pathlib import Path

from benchmark import config
from benchmark.suites import get_suite
from benchmark.suites.turkspell_v3 import TurkspellBenchmarkV3Suite


def _sha256(path: Path) -> str:
    """Compute SHA-256 over file contents normalized to LF for cross-platform determinism."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        content = f.read()
    h.update(content.replace(b"\r\n", b"\n"))
    return h.hexdigest()


def test_v3_manifest_and_files_exist():
    """Verify all V3 dataset files exist and match manifest metadata."""
    manifest_path = config.DATASETS["v3_manifest"]
    assert manifest_path.exists(), f"Missing manifest at {manifest_path}"

    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)

    assert manifest["version"] == "3.0"
    assert manifest["clean_count"] == 50000
    assert manifest["misspelled_tdk_count"] == 50000
    assert manifest["misspelled_dd_count"] in (49999, 50000)
    assert manifest["dd_clean_variants_count"] == 1000
    assert manifest["overgeneration_count"] == 1500

    # Check sha256 checksums
    for filename, expected_hash in manifest["sha256"].items():
        fpath = manifest_path.parent / filename
        assert fpath.exists(), f"Missing dataset file: {filename}"
        actual_hash = _sha256(fpath)
        assert actual_hash == expected_hash, f"SHA-256 mismatch for {filename}: expected {expected_hash}, got {actual_hash}"


def test_v3_clean_controls_integrity():
    """Verify clean controls have exactly 50,000 valid rows with zero data leakage."""
    clean_path = config.DATASETS["v3_clean"]
    with open(clean_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 50000
    required_cols = {"id", "input", "gold", "slice", "frequency_tier", "complexity", "source", "notes"}
    assert set(rows[0].keys()) == required_cols

    for r in rows:
        assert r["input"] == r["gold"], f"Clean row input != gold: {r['input']}"
        assert r["slice"] == "clean_control"
        assert len(r["input"].strip()) >= 2
        assert r["frequency_tier"] in {"tier1_high", "tier2_mid", "tier3_longtail"}


def test_v3_misspelled_tdk_slices():
    """Verify misspelled pairs cover all 8 balanced slices across 50,000 rows."""
    miss_path = config.DATASETS["v3_misspelled_tdk"]
    with open(miss_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 50000
    expected_slices = {
        "natural_human",
        "compound_segmentation",
        "morpho_agglutination",
        "orthography_circumflex",
        "phonological_confusable",
        "proper_apostrophe",
        "colloquial_spoken",
        "modern_lexicon",
    }
    actual_slices = {r["slice"] for r in rows}
    assert actual_slices == expected_slices, f"Unexpected slices: {actual_slices - expected_slices}"

    for r in rows:
        assert r["input"] != r["gold"], f"Misspelled row has input == gold: {r['input']}"
        assert len(r["input"].strip()) >= 2
        assert len(r["gold"].strip()) >= 2


def test_v3_overgeneration_traps_integrity():
    """Verify overgeneration traps dataset has 1,500 impossible pseudo-words."""
    overgen_path = config.DATASETS["v3_overgeneration"]
    with open(overgen_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 1500
    for r in rows:
        assert r["slice"] == "overgeneration_trap"
        assert len(r["input"].strip()) >= 5


def test_v3_suite_registry_and_subsets():
    """Verify V3 suite resolves in registry and produces balanced subsets."""
    suite = get_suite("v3")
    assert isinstance(suite, TurkspellBenchmarkV3Suite)
    assert suite.name == "v3"

    # Test limit on subsets
    subsets_smoke = suite.get_subsets(limit=20)
    assert "Turkspell Benchmark v3 (Flagship TDK)" in subsets_smoke
    assert "Turkspell Benchmark v3 (Dual-Standard / DD)" in subsets_smoke
    assert "Turkspell Benchmark v3 (Affix Overgeneration Traps)" in subsets_smoke

    flagship = subsets_smoke["Turkspell Benchmark v3 (Flagship TDK)"]
    assert len(flagship) == 20


def test_v3_single_word_token_contract():
    """Verify that every row across all Benchmark V3 datasets contains strictly single-word tokens (zero whitespace).
    
    Hunspell operates at the single-word token level delimited by whitespace. Open compounds
    with spaces (e.g. 'akıllı telefon', 'fark etmek') cannot be evaluated as single tokens.
    """
    for key in ["v3_clean", "v3_misspelled_tdk", "v3_misspelled_dd", "v3_clean_dd_variants", "v3_overgeneration"]:
        fpath = config.DATASETS[key]
        assert fpath.exists(), f"Dataset file missing: {fpath}"
        with open(fpath, encoding="utf-8") as f:
            for idx, r in enumerate(csv.DictReader(f), 1):
                inp = r.get("input", "")
                gold = r.get("gold", "")
                assert not any(c.isspace() for c in inp), (
                    f"Whitespace found in 'input' at {fpath.name}:{idx}: '{inp}'"
                )
                assert not any(c.isspace() for c in gold), (
                    f"Whitespace found in 'gold' at {fpath.name}:{idx}: '{gold}'"
                )


def test_v3_overgeneration_run_returns_standard_structure():
    """Verify V3 overgeneration traps return standard metrics/drops structure."""
    suite = TurkspellBenchmarkV3Suite()
    with patch("benchmark.suites.turkspell_v3.run_hunspell_l", return_value={"pseudo1", "pseudo2"}):
        with patch.object(
            suite,
            "get_subsets",
            return_value={
                "Turkspell Benchmark v3 (Affix Overgeneration Traps)": [
                    {"input": "pseudo1", "gold": "", "slice": "overgeneration_trap"},
                    {"input": "pseudo2", "gold": "", "slice": "overgeneration_trap"},
                    {"input": "leaked3", "gold": "", "slice": "overgeneration_trap"},
                ]
            },
        ):
            res = suite.run({"TestDict": "dummy_base"}, limit=3)

    entry = res["Turkspell Benchmark v3 (Affix Overgeneration Traps)"]["TestDict"]
    assert "metrics" in entry and "drops" in entry
    assert entry["metrics"]["total_misspelled"] == 3
    assert entry["metrics"]["precision"] == pytest.approx(66.6666, rel=1e-3)
    assert entry["drops"]["false_negatives"] == [("leaked3", "<pseudo-word>")]
