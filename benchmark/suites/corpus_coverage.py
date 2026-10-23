# -*- coding: utf-8 -*-
"""Corpus Coverage & Speed Benchmark Suite.

Evaluates vocabulary coverage, detection speed, and memory footprint
on a real-world magazine corpus (magazine_corpus.txt).
"""
import os
import re
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional

from benchmark.config import DATASETS
from benchmark.metrics import tlc
from benchmark.runner import run_hunspell_l

STRIP_CHARS = '"\'.?!,:;*()[]{}<>\u00ab\u00bb/\\#%&+=_-\u2013\u2014~|`'


def clean_token(token: str) -> Optional[str]:
    """Strip punctuation and validate token for corpus analysis."""
    token = token.strip(STRIP_CHARS)
    if not token or any(c.isdigit() for c in token) or not any(c.isalpha() for c in token):
        return None
    return token


def get_dict_file_size_mb(dict_base: str) -> float:
    aff = Path(dict_base + ".aff")
    dic = Path(dict_base + ".dic")
    total_bytes = 0
    if aff.exists():
        total_bytes += aff.stat().st_size
    if dic.exists():
        total_bytes += dic.stat().st_size
    return total_bytes / (1024 * 1024)


class CorpusCoverageSuite:
    name = "corpus"
    display_name = "Corpus Coverage & Speed"
    description = "Vocabulary coverage, throughput, and footprint on magazine_corpus.txt"

    def __init__(self):
        self._tokens_cache = None

    def load_tokens(self, limit: Optional[int] = None) -> Counter:
        corpus_path = DATASETS["magazine_corpus"]
        if not corpus_path.exists():
            raise FileNotFoundError(f"Corpus file not found: {corpus_path}")

        word_counter = Counter()
        with open(corpus_path, encoding="utf-8") as f:
            for line_idx, line in enumerate(f):
                if limit and line_idx >= limit:
                    break
                for raw_tok in line.split():
                    tok = clean_token(raw_tok)
                    if tok:
                        word_counter[tlc(tok)] += 1

        return word_counter

    def run(
        self,
        dictionaries: Dict[str, str],
        limit: Optional[int] = None,
        sample_size: int = 1000,
        seed: int = 42
    ) -> Dict[str, Dict[str, dict]]:
        print("Tokenizing corpus for coverage evaluation...")
        word_counter = self.load_tokens(limit=limit)
        total_tokens = sum(word_counter.values())
        unique_words = list(word_counter.keys())
        print(f"Loaded {total_tokens:,} tokens ({len(unique_words):,} unique words).")

        results = {}
        subset_name = "Corpus Vocabulary Coverage (Magazine)"
        results[subset_name] = {}

        for dict_name, dict_base in dictionaries.items():
            t0 = time.time()
            unrecognized = run_hunspell_l(unique_words, dict_base, timeout=180)
            duration = time.time() - t0

            unrec_tokens = sum(word_counter[w] for w in unrecognized)
            rec_tokens = total_tokens - unrec_tokens
            coverage_pct = (rec_tokens / total_tokens * 100.0) if total_tokens > 0 else 0.0

            unique_coverage_pct = (
                ((len(unique_words) - len(unrecognized)) / len(unique_words) * 100.0)
                if unique_words else 0.0
            )

            f1_coverage = (
                (2.0 * coverage_pct * unique_coverage_pct / (coverage_pct + unique_coverage_pct))
                if (coverage_pct + unique_coverage_pct) > 0.0
                else 0.0
            )

            file_size_mb = get_dict_file_size_mb(dict_base)

            # Map metrics to standard keys for table reporting
            results[subset_name][dict_name] = {
                "metrics": {
                    "precision": coverage_pct,            # Token Coverage %
                    "recall": unique_coverage_pct,         # Unique Word Coverage %
                    "f1": f1_coverage,
                    "top1": 0.0,
                    "top3": 0.0,
                    "top5": 0.0,
                    "mrr": 0.0,
                    "t_detection": duration,
                    "t_suggestion": 0.0,
                    "file_size_mb": file_size_mb,
                    "total_tokens": total_tokens,
                    "unrecognized_unique": len(unrecognized),
                },
                "drops": {
                    "false_positives": list(unrecognized),
                    "false_negatives": [],
                    "correction_drops": [],
                }
            }

        return results
