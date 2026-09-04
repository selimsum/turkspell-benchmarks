# -*- coding: utf-8 -*-
"""Benchmark Suites Registry."""
from typing import Dict, List

from benchmark.suites.circumflex import CircumflexSuite
from benchmark.suites.corpus_coverage import CorpusCoverageSuite
from benchmark.suites.gold_v4 import GoldV4Suite
from benchmark.suites.mukayese import MukayeseSuite
from benchmark.suites.synthetic_v3 import SyntheticV3Suite

SUITES = {
    "gold": GoldV4Suite(),
    "mukayese": MukayeseSuite(),
    "circumflex": CircumflexSuite(),
    "corpus": CorpusCoverageSuite(),
    "v3": SyntheticV3Suite(),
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
