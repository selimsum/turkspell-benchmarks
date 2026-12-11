# -*- coding: utf-8 -*-
"""Benchmark Result Reporting, Formatting, and Persistence.

Provides:
  - Aligned Unicode/ASCII console comparison tables.
  - JSON serialization of benchmark runs in results/.
  - Markdown summary table generation for README and reports.
  - Granular failure/drop reports written cleanly to results/drops/.
"""
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from benchmark.config import REPORTS_DIR, RESULTS_DIR


def sanitize_filename(name: str) -> str:
    """Sanitize string for safe filenames."""
    s = name.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s)
    return re.sub(r"[-\s]+", "_", s)


def _is_corpus_suite(suite_name: str) -> bool:
    low = suite_name.lower()
    return "corpus" in low or "aggregate coverage" in low


def format_results_table(results_by_dict: Dict[str, dict], suite_name: str) -> str:
    """Format evaluation results into an aligned terminal comparison table."""
    lines = []
    is_corpus = _is_corpus_suite(suite_name)

    if is_corpus:
        lines.append("\n" + "=" * 110)
        lines.append(f"BENCHMARK RESULTS: {suite_name.upper()}")
        lines.append("=" * 110)

        header = (
            f"{'Dictionary':<28} | {'Token Cov (%)':<13} | {'Unique Voc (%)':<14} | "
            f"{'F1 (%)':<9} | {'Size (MB)':<9} | {'Time (s)':<8}"
        )
        lines.append(header)
        lines.append("-" * 110)

        for dict_name, data in results_by_dict.items():
            m = data.get("metrics", data)
            tok_cov = f"{m.get('precision', 0):.2f}"
            uniq_cov = f"{m.get('recall', 0):.2f}"
            f1 = f"{m.get('f1', 0):.2f}"
            size_mb = f"{m.get('file_size_mb', 0):.2f}"
            time_str = f"{m.get('t_detection', 0):.1f}"

            row = (
                f"{dict_name:<28} | {tok_cov:<13} | {uniq_cov:<14} | "
                f"{f1:<9} | {size_mb:<9} | {time_str:<8}"
            )
            lines.append(row)

        lines.append("=" * 110 + "\n")
    else:
        lines.append("\n" + "=" * 125)
        lines.append(f"BENCHMARK RESULTS: {suite_name.upper()}")
        lines.append("=" * 125)

        header = (
            f"{'Dictionary':<28} | {'Prec (%)':<9} | {'Rec (%)':<9} | {'F1 (%)':<9} | "
            f"{'Top-1 (%)':<10} | {'Top-3 (%)':<10} | {'Top-5 (%)':<10} | {'MRR':<7} | {'Time (s)':<8}"
        )
        lines.append(header)
        lines.append("-" * 125)

        for dict_name, data in results_by_dict.items():
            m = data.get("metrics", data)
            prec = f"{m.get('precision', 0):.2f}"
            rec = f"{m.get('recall', 0):.2f}"
            f1 = f"{m.get('f1', 0):.2f}"
            top1 = f"{m.get('top1', 0):.2f}"
            top3 = f"{m.get('top3', 0):.2f}"
            top5 = f"{m.get('top5', 0):.2f}"
            mrr = f"{m.get('mrr', 0):.3f}"
            total_time = m.get("t_detection", 0) + m.get("t_suggestion", 0)
            time_str = f"{total_time:.1f}"

            row = (
                f"{dict_name:<28} | {prec:<9} | {rec:<9} | {f1:<9} | "
                f"{top1:<10} | {top3:<10} | {top5:<10} | {mrr:<7} | {time_str:<8}"
            )
            lines.append(row)

        lines.append("=" * 125 + "\n")
    return "\n".join(lines)


def format_markdown_table(results_by_dict: Dict[str, dict], suite_name: str) -> str:
    """Format evaluation results into GitHub-flavored Markdown."""
    lines = []
    lines.append(f"### {suite_name}\n")

    if _is_corpus_suite(suite_name):
        lines.append("| Dictionary | Token Coverage (%) | Unique Vocab (%) | F1 Score (%) | File Size (MB) | Time (s) |")
        lines.append("|---|---|---|---|---|---|")

        for dict_name, data in results_by_dict.items():
            m = data.get("metrics", data)
            lines.append(
                f"| **{dict_name}** | {m.get('precision', 0):.2f} | {m.get('recall', 0):.2f} | "
                f"{m.get('f1', 0):.2f} | {m.get('file_size_mb', 0):.2f} | {m.get('t_detection', 0):.1f} |"
            )
    else:
        lines.append("| Dictionary | Precision (%) | Recall (%) | F1 (%) | Top-1 (%) | Top-3 (%) | Top-5 (%) | MRR |")
        lines.append("|---|---|---|---|---|---|---|---|")

        for dict_name, data in results_by_dict.items():
            m = data.get("metrics", data)
            lines.append(
                f"| **{dict_name}** | {m.get('precision', 0):.2f} | {m.get('recall', 0):.2f} | "
                f"{m.get('f1', 0):.2f} | {m.get('top1', 0):.2f} | {m.get('top3', 0):.2f} | "
                f"{m.get('top5', 0):.2f} | {m.get('mrr', 0):.3f} |"
            )
    lines.append("")
    return "\n".join(lines)


def save_json_results(
    all_results: Dict[str, Any],
    suite_name: str,
    output_dir: Path = RESULTS_DIR,
    timestamp: Optional[str] = None,
) -> Path:
    """Save run metrics to JSON in results/."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if not timestamp:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_suite = sanitize_filename(suite_name)
    filepath = output_dir / f"{timestamp}_{safe_suite}.json"
    
    # Strip heavy drops data if present for lightweight JSON summary
    clean_results = {}
    for s_name, dict_map in all_results.items():
        clean_results[s_name] = {}
        for d_name, d_val in dict_map.items():
            clean_results[s_name][d_name] = d_val.get("metrics", d_val)
            
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(clean_results, f, indent=2, ensure_ascii=False)
        
    return filepath


def format_failed_words_section(
    dict_name: str,
    subset_name: str,
    drops_data: dict,
    metrics: Optional[dict] = None,
) -> str:
    """Format detailed failed words (drops) for a single dictionary evaluation."""
    lines = []
    lines.append("-" * 100)
    lines.append(f"SUBSET:     {subset_name}")
    lines.append(f"DICTIONARY: {dict_name}")
    lines.append("-" * 100)
    
    fps = drops_data.get("false_positives", [])
    fns = drops_data.get("false_negatives", [])
    correction_drops = drops_data.get("correction_drops", [])
    
    if metrics:
        m = metrics.get("metrics", metrics)
        prec = f"{m.get('precision', 0):.2f}%"
        rec = f"{m.get('recall', 0):.2f}%"
        f1 = f"{m.get('f1', 0):.2f}%"
        top1 = f"{m.get('top1', 0):.2f}%"
        top3 = f"{m.get('top3', 0):.2f}%"
        top5 = f"{m.get('top5', 0):.2f}%"
        mrr = f"{m.get('mrr', 0):.3f}"
        lines.append(
            f"Metrics: Prec={prec} | Rec={rec} | F1={f1} | "
            f"Top-1={top1} | Top-3={top3} | Top-5={top5} | MRR={mrr}"
        )
        slice_metrics = m.get("slice_metrics")
        if slice_metrics:
            lines.append("Per-Slice Breakdown:")
            for slc_name, sm in sorted(slice_metrics.items()):
                lines.append(
                    f"  * {slc_name:<24} (n={sm.get('count', 0):<5}): "
                    f"Rec={sm.get('recall', 0):6.2f}% (FN={sm.get('fn', 0):<2}) | "
                    f"Top-1={sm.get('top1', 0):6.2f}% | Top-5={sm.get('top5', 0):6.2f}% | MRR={sm.get('mrr', 0):.3f}"
                )
    
    lines.append("Failure Counts Summary:")
    lines.append(f"  - False Positives (Clean words flagged as typos):       {len(fps)}")
    lines.append(f"  - False Negatives (Misspelled words accepted as valid): {len(fns)}")
    lines.append(f"  - Suggestion Drops (Top-1 Gold Missing):                {len(correction_drops)}")
    lines.append("")
    
    # 1. False Positives
    lines.append(f"--- 1. False Positives (Clean words flagged as typos: {len(fps)}) ---")
    if fps:
        for w in sorted(set(fps)):
            lines.append(f"  - '{w}'")
    else:
        lines.append("  None (Perfect clean word recognition!)")
    lines.append("")
    
    # 2. False Negatives
    lines.append(f"--- 2. False Negatives (Misspelled words accepted as valid: {len(fns)}) ---")
    if fns:
        for inp_w, gold_w in sorted(fns, key=lambda x: x[0]):
            lines.append(f"  - Input: '{inp_w}' | Expected (Gold): '{gold_w}'")
    else:
        lines.append("  None (Perfect typo detection!)")
    lines.append("")
    
    # 3. Suggestion Drops
    lines.append(f"--- 3. Suggestion Drops (Top-1 Gold Missing: {len(correction_drops)}) ---")
    if correction_drops:
        for inp_w, gold_w, sugs in sorted(correction_drops, key=lambda x: x[0]):
            sugs_str = ", ".join(sugs) if sugs else "None"
            lines.append(f"  - Input: '{inp_w}' | Expected: '{gold_w}' | Suggestions: [{sugs_str}]")
    else:
        lines.append("  None (Perfect suggestion ranking!)")
    lines.append("")
    
    return "\n".join(lines)


def save_text_report(
    all_results: Dict[str, Any],
    suite_name: str,
    output_dir: Path = RESULTS_DIR,
    timestamp: Optional[str] = None,
) -> Path:
    """Save complete benchmark results including summary tables and failed words as a .txt report."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if not timestamp:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_suite = sanitize_filename(suite_name)
    filepath = output_dir / f"{timestamp}_{safe_suite}_report.txt"
    latest_filepath = output_dir / "latest_report.txt"
    
    doc = []
    doc.append("=" * 125)
    doc.append("TURKSPELL BENCHMARK REPORT")
    doc.append(f"Suite:      {suite_name.upper()}")
    doc.append(f"Timestamp:  {datetime.now().isoformat()}")
    doc.append("=" * 125)
    doc.append("")
    
    # Part 1: Results Summary Tables
    doc.append("PART 1: BENCHMARK RESULTS TABLES")
    doc.append("-" * 125)
    for subset_name, dict_results in all_results.items():
        table_str = format_results_table(dict_results, subset_name)
        doc.append(table_str)
        doc.append("")
        
    # Part 2: Failed Words / Drops Breakdown (Turkspell Only)
    doc.append("\n" + "=" * 125)
    doc.append("PART 2: FAILED WORDS BREAKDOWN (DROPS - TURKSPELL ONLY)")
    doc.append("=" * 125 + "\n")
    
    has_any_drops = False
    for subset_name, dict_results in all_results.items():
        for d_name, d_res in dict_results.items():
            if "turkspell" not in d_name.lower():
                continue
            drops = d_res.get("drops")
            if drops:
                has_any_drops = True
                section_str = format_failed_words_section(
                    dict_name=d_name,
                    subset_name=subset_name,
                    drops_data=drops,
                    metrics=d_res.get("metrics"),
                )
                doc.append(section_str)
                doc.append("")
                
    if not has_any_drops:
        doc.append("No failure/drop data recorded for Turkspell in this run.\n")
        
    full_text = "\n".join(doc)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(full_text)
        
    # Also write to latest_report.txt for quick inspection
    with open(latest_filepath, "w", encoding="utf-8") as f:
        f.write(full_text)
        
    return filepath


def write_drops_report(
    dict_name: str,
    suite_name: str,
    drops_data: dict,
    metrics: Optional[dict] = None,
    output_dir: Path = REPORTS_DIR,
) -> Path:
    """Write an organized, human-readable drop/failure report to results/drops/."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_dict = sanitize_filename(dict_name)
    safe_suite = sanitize_filename(suite_name)
    filepath = output_dir / f"{safe_dict}_{safe_suite}_drops.txt"
    
    fps = drops_data.get("false_positives", [])
    fns = drops_data.get("false_negatives", [])
    correction_drops = drops_data.get("correction_drops", [])
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("TURKSPELL BENCHMARK DROPS REPORT\n")
        f.write(f"Dictionary: {dict_name}\n")
        f.write(f"Suite:      {suite_name}\n")
        f.write(f"Timestamp:  {datetime.now().isoformat()}\n")
        
        if metrics:
            m = metrics.get("metrics", metrics)
            prec = f"{m.get('precision', 0):.2f}%"
            rec = f"{m.get('recall', 0):.2f}%"
            f1 = f"{m.get('f1', 0):.2f}%"
            top1 = f"{m.get('top1', 0):.2f}%"
            top3 = f"{m.get('top3', 0):.2f}%"
            top5 = f"{m.get('top5', 0):.2f}%"
            mrr = f"{m.get('mrr', 0):.3f}"
            f.write(
                f"Metrics:    Prec={prec} | Rec={rec} | F1={f1} | "
                f"Top-1={top1} | Top-3={top3} | Top-5={top5} | MRR={mrr}\n"
            )
            
        f.write("=" * 80 + "\n\n")
        
        # 1. False Positives (Clean words erroneously flagged as errors)
        f.write(f"--- 1. False Positives (Clean words flagged as typos: {len(fps)}) ---\n")
        if fps:
            for w in sorted(set(fps)):
                f.write(f"  - '{w}'\n")
        else:
            f.write("  None (Perfect clean word recognition!)\n")
        f.write("\n")
        
        # 2. False Negatives (Misspelled words erroneously accepted)
        f.write(f"--- 2. False Negatives (Misspelled words accepted as valid: {len(fns)}) ---\n")
        if fns:
            for inp_w, gold_w in sorted(fns, key=lambda x: x[0]):
                f.write(f"  - Input: '{inp_w}' | Expected (Gold): '{gold_w}'\n")
        else:
            f.write("  None (Perfect typo detection!)\n")
        f.write("\n")
        
        # 3. Correction Drops (Failed Top-1 Suggestions)
        f.write(f"--- 3. Suggestion Drops (Top-1 Gold Missing: {len(correction_drops)}) ---\n")
        if correction_drops:
            for inp_w, gold_w, sugs in sorted(correction_drops, key=lambda x: x[0]):
                sugs_str = ", ".join(sugs) if sugs else "None"
                f.write(f"  - Input: '{inp_w}' | Expected: '{gold_w}' | Suggestions: [{sugs_str}]\n")
        else:
            f.write("  None (Perfect suggestion ranking!)\n")
        f.write("\n")
        
    return filepath
