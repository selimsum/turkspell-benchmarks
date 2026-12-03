# -*- coding: utf-8 -*-
"""Command-Line Interface for Turkspell Benchmark Suite."""
import argparse
import io
import os
import sys
from typing import Dict, List, Optional

from benchmark.config import (
    get_available_dictionaries,
    get_competitor_dictionaries,
    get_turkspell_dictionaries,
)
from benchmark.reporter import (
    format_markdown_table,
    format_results_table,
    save_json_results,
    save_text_report,
    write_drops_report,
)
from benchmark.suites import SUITES, get_suite, list_suites

# Ensure UTF-8 stdout encoding on Windows
if sys.platform == "win32":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def prompt_dict_selection() -> str:
    """Interactively ask the user which dictionaries to benchmark."""
    print("\n" + "=" * 65)
    print("  DICTIONARY SELECTION")
    print("=" * 65)
    print("  [1] Turkspell (Universal) (Default - fast single-dictionary run)")
    print("  [2] All Turkspell Profiles (Gold TDK, Dil Derneği, Universal)")
    print("  [3] Competitor Engines Only (harunzafer, selimsum, tdd-ai, vdemir, Windows Spell API)")
    print("  [4] Complete Comparison (All available dictionaries)")
    print("-" * 65)
    try:
        choice = input("Enter choice [1-4] (default 1): ").strip()
    except (EOFError, KeyboardInterrupt):
        choice = "1"

    mapping = {
        "1": "turkspell",
        "2": "turkspell_all",
        "3": "competitors",
        "4": "all",
        "": "turkspell",
    }
    selected = mapping.get(choice, "turkspell")
    print(f"Selected dictionary mode: {selected}\n")
    return selected


def prompt_suite_selection() -> str:
    """Interactively ask the user which benchmark suite to run."""
    print("=" * 65)
    print("  BENCHMARK SUITE SELECTION")
    print("=" * 65)
    print("  [1] Turkspell Benchmark v3 (TURK-FIDELITY: 35k tokens, 8 slices) [Recommended]")
    print("  [2] Turkspell Benchmark v2 (Legacy Flagship: 25k tokens, 7 slices)")
    print("  [3] Deep Affixation (Agglutinative Stress Test)")
    print("  [4] Mukayese Clean (Academic V1 & V2)")
    print("  [5] Circumflex (Şapka / TDK vs Dil Derneği Standard)")
    print("  [6] Proper Nouns & Apostrophe Inflection (NER-based)")
    print("  [7] Abbreviations & Sentence Boundaries (trseg-41 & TDK)")
    print("  [8] Multi-Domain Corpus Coverage & Speed (Magazine, News, Wiki)")
    print("  [9] Gold V4 (Official Synthetic Suite)")
    print("  [10] All Benchmark Suites")



    print("-" * 65)
    try:
        choice = input("Enter choice [1-10] (default 1): ").strip()
    except (EOFError, KeyboardInterrupt):
        choice = "1"

    mapping = {
        "1": "v3",
        "2": "v2",
        "3": "deep_affix",
        "4": "mukayese",
        "5": "circumflex",
        "6": "proper_nouns",
        "7": "abbreviations",
        "8": "corpus",
        "9": "gold",
        "10": "all",
        "": "v3",
    }
    selected = mapping.get(choice, "v3")
    print(f"Selected suite: {selected}\n")
    return selected


def resolve_dictionaries(dict_arg: Optional[str], interactive: bool = True) -> Dict[str, str]:
    """Resolve dictionary choices to a dict of {display_name: dict_base}."""
    if not dict_arg:
        if interactive and sys.stdin.isatty():
            dict_arg = prompt_dict_selection()
        else:
            dict_arg = "turkspell"

    if "," in dict_arg:
        parts = [p.strip() for p in dict_arg.split(",") if p.strip()]
        if not parts:
            raise ValueError(f"No matching dictionary found for '{dict_arg}'.")
        combined: Dict[str, str] = {}
        for part in parts:
            combined.update(resolve_dictionaries(part, interactive=False))
        return combined

    mode = dict_arg.lower().strip()
    available_all = get_available_dictionaries("all")
    turkspell_all = get_turkspell_dictionaries()
    competitors = get_competitor_dictionaries()

    if mode in ("turkspell", "universal", "gold", "default"):
        # Just Turkspell Default (Universal)
        for name, path in turkspell_all.items():
            if "Universal" in name:
                return {name: path}
        return dict(list(turkspell_all.items())[:1]) if turkspell_all else {}

    elif mode in ("turkspell_all", "profiles"):
        return turkspell_all

    elif mode in ("competitors", "ext", "external"):
        return competitors

    elif mode in ("all", "*"):
        return available_all

    else:
        # Match specific substring in available dictionary names
        matched = {
            k: v for k, v in available_all.items()
            if mode in k.lower() or mode in v.lower()
        }
        if matched:
            return matched
        raise ValueError(
            f"No matching dictionary found for '{dict_arg}'. "
            f"Available dictionaries: {list(available_all.keys())}"
        )



def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Turkspell Benchmarks: Unified Turkish Spell Checking Benchmark Suite",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  python run.py                             # Interactive suite & dictionary prompts
  python run.py --suite gold                # Run Gold V4 suite
  python run.py --suite circumflex --limit 50  # Quick smoke test of circumflex suite
  python run.py --suite all --dict all      # Run complete comparison leaderboard
  python run.py --suite corpus              # Test vocabulary coverage on magazine corpus
""",
    )

    parser.add_argument(
        "--suite",
        "-s",
        type=str,
        default=None,
        choices=list(SUITES.keys()) + ["all"],
        help="Benchmark suite to run (gold, mukayese, circumflex, corpus, v4, all)",
    )
    parser.add_argument(
        "--dict",
        "-d",
        type=str,
        default=None,
        help="Dictionary to evaluate: 'turkspell', 'turkspell_all', 'competitors', 'all', 'winspell', substring, or comma-separated list (e.g. 'turkspell,winspell')",
    )
    parser.add_argument(
        "--limit",
        "-n",
        type=int,
        default=None,
        help="Limit number of test rows for fast smoke testing",
    )
    parser.add_argument(
        "--sample-size",
        type=int,
        default=1000,
        help="Number of misspelled words to sample for suggestion ranking (default: 1000)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for suggestion sampling (default: 42)",
    )
    parser.add_argument(
        "--no-report",
        action="store_true",
        help="Disable generating individual drop reports in results/drops/",
    )
    parser.add_argument(
        "--format",
        choices=["table", "markdown", "json"],
        default="table",
        help="Terminal output format (default: table)",
    )
    parser.add_argument(
        "--non-interactive",
        action="store_true",
        help="Do not prompt interactively if arguments are omitted",
    )
    parser.add_argument(
        "--corpus",
        type=str,
        default=None,
        choices=["magazine", "news", "wiki", "all"],
        help="Target domain corpus for corpus coverage benchmark (magazine, news, wiki, all)",
    )

    return parser


def run_cli():
    parser = build_parser()
    args = parser.parse_args()

    interactive = not args.non_interactive

    # 1. Resolve Suite
    suite_key = args.suite
    if not suite_key:
        if interactive and sys.stdin.isatty():
            suite_key = prompt_suite_selection()
        else:
            suite_key = "v2"

    # 2. Resolve Dictionaries
    selected_dicts = resolve_dictionaries(args.dict, interactive=interactive)
    if not selected_dicts:
        print("Error: No dictionaries found to evaluate.")
        sys.exit(1)

    print(f"Dictionaries to evaluate: {list(selected_dicts.keys())}")

    canonical_suites = ["v3", "v2", "mukayese", "circumflex", "proper_nouns", "abbreviations", "gold", "deep_affix", "corpus"]
    suites_to_run = canonical_suites if suite_key == "all" else [suite_key]
    all_suite_results = {}

    for s_key in suites_to_run:
        suite = get_suite(s_key)
        print(f"\n>>> Running Suite: {suite.display_name}...")
        run_kwargs = {
            "dictionaries": selected_dicts,
            "limit": args.limit,
            "sample_size": args.sample_size,
            "seed": args.seed,
        }
        if s_key == "corpus" and getattr(args, "corpus", None) and args.corpus != "all":
            run_kwargs["selected_corpus"] = args.corpus
        suite_results = suite.run(**run_kwargs)








        all_suite_results.update(suite_results)

        for subset_name, dict_results in suite_results.items():
            # Format and display
            if args.format == "table":
                print(format_results_table(dict_results, subset_name))
            elif args.format == "markdown":
                print(format_markdown_table(dict_results, subset_name))

            # Save drop reports (Turkspell only)
            if not args.no_report:
                for d_name, d_res in dict_results.items():
                    if "turkspell" not in d_name.lower():
                        continue
                    drops = d_res.get("drops")
                    if drops:
                        write_drops_report(
                            dict_name=d_name,
                            suite_name=subset_name,
                            drops_data=drops,
                            metrics=d_res.get("metrics"),
                        )
                

    # Save timestamped results and reports
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = save_json_results(all_suite_results, suite_key, timestamp=timestamp)
    txt_path = save_text_report(all_suite_results, suite_key, timestamp=timestamp)

    print(f"\nMetrics JSON saved to: {json_path}")
    print(f"Benchmark text report with failed words saved to: {txt_path}")
    if not args.no_report:
        print("Detailed drop reports (Turkspell only) saved to: results/drops/")
