# -*- coding: utf-8 -*-
"""Benchmark Suites Registry."""
from typing import Dict, List

from benchmark.suites.circumflex import CircumflexSuite
from benchmark.suites.corpus_coverage import CorpusCoverageSuite
from benchmark.suites.deep_affix import DeepAffixSuite
from benchmark.suites.gold_v4 import GoldV4Suite
from benchmark.suites.mukayese import MukayeseSuite
from benchmark.suites.proper_nouns import ProperNounsSuite
from benchmark.suites.abbreviations import AbbreviationsSuite
from benchmark.suites.turkspell_v1 import TurkspellBenchmarkV1Suite
from benchmark.suites.turkspell_v2 import TurkspellBenchmarkV2Suite
from benchmark.suites.turkspell_v3 import TurkspellBenchmarkV3Suite

SUITES = {
    "v3": TurkspellBenchmarkV3Suite(),
    "turkspell_v3": TurkspellBenchmarkV3Suite(),
    "fidelity": TurkspellBenchmarkV3Suite(),
    "flagship_v3": TurkspellBenchmarkV3Suite(),
    "v2": TurkspellBenchmarkV2Suite(),
    "turkspell_v2": TurkspellBenchmarkV2Suite(),
    "flagship": TurkspellBenchmarkV2Suite(),
    "v1": TurkspellBenchmarkV1Suite(),
    "turkspell_v1": TurkspellBenchmarkV1Suite(),
    "flagship_v1": TurkspellBenchmarkV1Suite(),
    "gold": GoldV4Suite(),
    "mukayese": MukayeseSuite(),
    "circumflex": CircumflexSuite(),
    "proper_nouns": ProperNounsSuite(),
    "ner": ProperNounsSuite(),
    "apostrophe": ProperNounsSuite(),
    "abbreviations": AbbreviationsSuite(),
    "abbrev": AbbreviationsSuite(),
    "trseg": AbbreviationsSuite(),
    "corpus": CorpusCoverageSuite(),
    "deep_affix": DeepAffixSuite(),
    "affix": DeepAffixSuite(),
}


def get_suite(name: str):
    """Retrieve benchmark suite by key."""
    key = name.lower().strip()
    if key not in SUITES:
        raise KeyError(
            f"Unknown benchmark suite '{name}'. Available suites: {list(SUITES.keys())}"
        )
    return SUITES[key]


def list_suites() -> List[dict]:
    """Return summary of all registered suites."""
    return [
        {
            "key": key,
            "name": suite.display_name,
            "description": suite.description,
        }
        for key, suite in SUITES.items()
    ]
