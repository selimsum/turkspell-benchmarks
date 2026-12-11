# -*- coding: utf-8 -*-
"""Extended Multi-Domain Corpus Coverage & Speed Benchmark Suite.

Evaluates vocabulary coverage, detection speed, and memory footprint across
real-world Turkish text domains:
1. Wikipedia Corpus (Academic, encyclopedic, science, history - bundled CC BY-SA 4.0)
2. News Corpus (Optional local corpus from TR-News; excluded from repo due to copyright)
3. Magazine Corpus (Optional local corpus; excluded from repo due to copyright)
"""
import os
import re
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from benchmark.config import DATASETS
from benchmark.metrics import tlc
from benchmark.runner import run_hunspell_l
from benchmark.win_spell import is_winspell_target

STRIP_CHARS = '"\'.?!,:;*()[]{}<>\u00ab\u00bb/\\#%&+=_-\u2013\u2014~|`'


def clean_token(token: str) -> Optional[str]:
    """Strip punctuation and validate token for corpus analysis."""
    token = token.strip(STRIP_CHARS)
    if not token or any(c.isdigit() for c in token) or not any(c.isalpha() for c in token):
        return None
    return token


def get_dict_file_size_mb(dict_base: str) -> float:
    if is_winspell_target(dict_base):
        return 0.0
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
    display_name = "Corpus Coverage & Speed (Multi-Domain)"
    description = "Vocabulary coverage across bundled Wikipedia (trwiki) and optional local News/Magazine corpora"

    def __init__(self):
        self._tokens_cache = {}

    def get_corpora(self) -> Dict[str, Tuple[str, Path]]:
        """Return registered corpora with their display labels and file paths."""
        corpora = {}
        if "magazine_corpus" in DATASETS and DATASETS["magazine_corpus"].exists():
            corpora["magazine"] = ("Magazine Corpus (Culture & Essays)", DATASETS["magazine_corpus"])
        if "news_corpus" in DATASETS and DATASETS["news_corpus"].exists():
            corpora["news"] = ("News Corpus (Media & Economy - trnews)", DATASETS["news_corpus"])
        if "wiki_corpus" in DATASETS and DATASETS["wiki_corpus"].exists():
            corpora["wiki"] = ("Wikipedia Corpus (Academic & Science - trwiki)", DATASETS["wiki_corpus"])
        return corpora

    def load_tokens(self, corpus_key: str = "wiki", limit: Optional[int] = None) -> Counter:
        cache_key = (corpus_key, limit)
        if cache_key in self._tokens_cache:
            return self._tokens_cache[cache_key]

        corpora = self.get_corpora()
        if corpus_key not in corpora:
            raise KeyError(f"Unknown corpus '{corpus_key}'. Available: {list(corpora.keys())}")

        _, corpus_path = corpora[corpus_key]
        word_counter = Counter()
        with open(corpus_path, encoding="utf-8") as f:
            for line_idx, line in enumerate(f):
                if limit and line_idx >= limit:
                    break
                for raw_tok in line.split():
                    tok = clean_token(raw_tok)
                    if tok:
                        word_counter[tlc(tok)] += 1

        self._tokens_cache[cache_key] = word_counter
        return word_counter

    def run(
        self,
        dictionaries: Dict[str, str],
        limit: Optional[int] = None,
        sample_size: int = 1000,
        seed: int = 42,
        selected_corpus: Optional[str] = None
    ) -> Dict[str, Dict[str, dict]]:
        corpora = self.get_corpora()
        if not corpora:
            raise FileNotFoundError("No corpus files found in data/corpora directory.")

        if selected_corpus and selected_corpus != "all" and selected_corpus not in corpora:
            if selected_corpus == "news":
                raise FileNotFoundError(
                    "News corpus (data/corpora/news_corpus.txt) is excluded from this repository "
                    "due to copyright. Generate it locally with 'python tools/build_extended_corpora.py' "
                    "or run with '--corpus wiki'."
                )
            if selected_corpus == "magazine":
                raise FileNotFoundError(
                    "Magazine corpus (data/corpora/magazine_corpus.txt) is excluded from this repository "
                    "due to copyright. Place a local UTF-8 text corpus at data/corpora/magazine_corpus.txt "
                    "or run with '--corpus wiki'."
                )
            raise FileNotFoundError(
                f"Corpus '{selected_corpus}' is not available. Available: {list(corpora.keys())}"
            )

        target_keys = [selected_corpus] if (selected_corpus and selected_corpus in corpora) else list(corpora.keys())
        results = {}

        # Aggregation accumulators across all evaluated corpora
        agg_total_tokens = 0
        agg_rec_tokens = {d: 0 for d in dictionaries}
        agg_unique_words = Counter()
        agg_unrecognized_by_dict = {d: set() for d in dictionaries}
        agg_duration = {d: 0.0 for d in dictionaries}

        for c_key in target_keys:
            display_title, _ = corpora[c_key]
            subset_name = f"Corpus Coverage ({display_title})"
            results[subset_name] = {}

            print(f"Tokenizing {display_title}...")
            word_counter = self.load_tokens(c_key, limit=limit)
            total_tokens = sum(word_counter.values())
            unique_words = list(word_counter.keys())
            agg_total_tokens += total_tokens
            agg_unique_words.update(word_counter)

            print(f"Loaded {total_tokens:,} tokens ({len(unique_words):,} unique words) from {c_key}.")

            for dict_name, dict_base in dictionaries.items():
                t0 = time.time()
                unrecognized = run_hunspell_l(unique_words, dict_base, timeout=180)
                duration = time.time() - t0
                agg_duration[dict_name] += duration

                unrec_tokens = sum(word_counter[w] for w in unrecognized)
                rec_tokens = total_tokens - unrec_tokens
                agg_rec_tokens[dict_name] += rec_tokens
                agg_unrecognized_by_dict[dict_name].update(unrecognized)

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

        # If more than one corpus was evaluated, compute the overall aggregate summary
        if len(target_keys) > 1 and agg_total_tokens > 0:
            agg_subset_name = "Corpus Coverage (Overall Multi-Domain Aggregate)"
            results[agg_subset_name] = {}
            total_unique_agg = len(agg_unique_words)

            for dict_name, dict_base in dictionaries.items():
                overall_rec = agg_rec_tokens[dict_name]
                overall_coverage_pct = (overall_rec / agg_total_tokens * 100.0)
                unrec_unique_count = len(agg_unrecognized_by_dict[dict_name])
                overall_unique_pct = (
                    ((total_unique_agg - unrec_unique_count) / total_unique_agg * 100.0)
                    if total_unique_agg > 0 else 0.0
                )
                overall_f1 = (
                    (2.0 * overall_coverage_pct * overall_unique_pct / (overall_coverage_pct + overall_unique_pct))
                    if (overall_coverage_pct + overall_unique_pct) > 0.0
                    else 0.0
                )
                file_size_mb = get_dict_file_size_mb(dict_base)

                results[agg_subset_name][dict_name] = {
                    "metrics": {
                        "precision": overall_coverage_pct,
                        "recall": overall_unique_pct,
                        "f1": overall_f1,
                        "top1": 0.0,
                        "top3": 0.0,
                        "top5": 0.0,
                        "mrr": 0.0,
                        "t_detection": agg_duration[dict_name],
                        "t_suggestion": 0.0,
                        "file_size_mb": file_size_mb,
                        "total_tokens": agg_total_tokens,
                        "unrecognized_unique": unrec_unique_count,
                    },
                    "drops": {
                        "false_positives": list(agg_unrecognized_by_dict[dict_name]),
                        "false_negatives": [],
                        "correction_drops": [],
                    }
                }

        return results
