# -*- coding: utf-8 -*-
"""Unified Hunspell Execution and Evaluation Engine.

High-performance runner for Turkish spell checker benchmarks.
Supports streaming detection (-l) and parallel chunked suggestions (-a).
"""
import os
import random
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from benchmark.metrics import (
    compute_detection_metrics,
    compute_suggestion_metrics,
    is_suffix_stripped,
    norm_space,
    normalize_word,
)


def _resolve_dict_base(dict_base: str) -> str:
    """Ensure dict_base points to the .aff/.dic prefix, not a bare directory."""
    p = Path(dict_base)
    if p.is_dir():
        for cand in ("tr", "tr_TR", "tur"):
            if (p / f"{cand}.dic").exists():
                return str(p / cand).replace("\\", "/")
        for f in sorted(p.iterdir()):
            if f.suffix == ".dic":
                return str(p / f.stem).replace("\\", "/")
    return str(p).replace("\\", "/")


def run_hunspell_l(words: List[str], dict_base: str, timeout: int = 120) -> Set[str]:
    """Run hunspell -l on words in a single streaming pass; return unrecognized words."""
    if not words:
        return set()
    
    # Standardize dictionary path for hunspell CLI
    dic_path = _resolve_dict_base(dict_base)
    
    try:
        p = subprocess.run(
            ["hunspell", "-d", dic_path, "-l"],
            input="\n".join(words) + "\n",
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        if p.returncode != 0 and not p.stdout:
            raise RuntimeError(f"hunspell -l failed on {dic_path}: {p.stderr.strip()[:200]}")
        return {w.strip() for w in p.stdout.splitlines() if w.strip()}
    except subprocess.TimeoutExpired:
        print(f"Warning: hunspell -l timed out after {timeout}s on {len(words)} words for {dict_base}")
        return set()


def parse_hunspell_a_output(stdout: str, words: List[str]) -> Dict[str, List[str]]:
    """Parse hunspell -a output in lockstep with the query words."""
    sugs: Dict[str, List[str]] = {w: [] for w in words}
    lines = stdout.splitlines()
    word_idx = 0
    num_words = len(words)
    
    for line in lines:
        line = line.strip()
        if not line:
            # Empty line indicates end of response for current input word
            word_idx += 1
            continue
        if line.startswith("@"):
            continue
            
        cur_word = words[word_idx] if word_idx < num_words else None
        
        if line.startswith("&"):
            # & <original> <count> <offset>: <sug1>, <sug2>, ...
            parts = line.split(":", 1)
            tokens = parts[0].split()
            orig = tokens[1] if len(tokens) > 1 else cur_word
            raw_sugs = [s.strip() for s in parts[1].split(",") if s.strip()] if len(parts) > 1 else []
            if orig:
                sugs[orig] = raw_sugs
            elif cur_word:
                sugs[cur_word] = raw_sugs
        elif line.startswith(("#", "?")):
            tokens = line.split()
            orig = tokens[1] if len(tokens) > 1 else cur_word
            if orig:
                sugs[orig] = []
            elif cur_word:
                sugs[cur_word] = []
        elif line[0] in ("*", "+", "-"):
            if cur_word:
                sugs[cur_word] = []
                
    return sugs


def run_hunspell_a_chunk(words: List[str], dict_base: str, timeout: int = 180) -> Dict[str, List[str]]:
    """Run hunspell -a on a chunk of words and parse suggestions with timeout fallback."""
    if not words:
        return {}
    
    dic_path = str(Path(dict_base)).replace("\\", "/")
    
    try:
        p = subprocess.run(
            ["hunspell", "-d", dic_path, "-a"],
            input="\n".join(words) + "\n",
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return parse_hunspell_a_output(p.stdout, words)
    except subprocess.TimeoutExpired:
        # If chunk is large, subdivide and retry to isolate problematic words
        if len(words) > 10:
            mid = len(words) // 2
            left = run_hunspell_a_chunk(words[:mid], dict_base, timeout=timeout)
            right = run_hunspell_a_chunk(words[mid:], dict_base, timeout=timeout)
            return {**left, **right}
        else:
            print(f"Warning: hunspell -a timed out after {timeout}s on {len(words)} words: {words[:3]}...")
            return {w: [] for w in words}


def run_hunspell_a_parallel(
    words: List[str],
    dict_base: str,
    chunk_size: int = 50,
    max_workers: Optional[int] = None,
) -> Dict[str, List[str]]:
    """Run hunspell -a with parallel chunking to maximize throughput across CPU cores."""
    if not words:
        return {}
    
    if max_workers is None:
        cpu_cnt = os.cpu_count() or 4
        # Scale with CPU core count, capped between 2 and 8 workers to prevent thrashing
        max_workers = max(2, min(8, cpu_cnt // 2 if cpu_cnt >= 8 else cpu_cnt))
    
    # If list is small enough, run in a single process to avoid re-parsing dictionary
    if len(words) <= chunk_size:
        return run_hunspell_a_chunk(words, dict_base)
    
    chunks = [words[i:i + chunk_size] for i in range(0, len(words), chunk_size)]
    combined_sugs: Dict[str, List[str]] = {}
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(run_hunspell_a_chunk, chunk, dict_base) for chunk in chunks]
        for f in futures:
            combined_sugs.update(f.result())
            
    return combined_sugs



def evaluate_spellchecker(
    dict_base: str,
    rows: List[dict],
    sample_size: int = 1000,
    seed: int = 42,
    evaluate_suggestions: bool = True
) -> dict:
    """Evaluate a Hunspell dictionary on a dataset of test pairs (gold, input).
    
    Returns standard metrics dictionary with detection, correction, timing,
    and lists of dropped words for diagnostics.
    """
    # 1. Separate into clean controls and misspelled test cases
    clean_words = []
    misspelled_pairs = []
    
    for r in rows:
        gold = r.get("gold", "").strip()
        inp = r.get("input", "").strip()
        if not gold and not inp:
            continue
        if is_suffix_stripped(gold, inp):
            continue
            
        if inp == gold:
            clean_words.append(inp)
        else:
            misspelled_pairs.append((inp, gold))
            
    # 2. Run Error Detection Pass
    t0_det = time.time()
    all_unique_inputs = list(set(clean_words + [p[0] for p in misspelled_pairs]))
    unrecognized = run_hunspell_l(all_unique_inputs, dict_base)
    t_det = time.time() - t0_det
    
    # Clean words flagged by hunspell are False Positives
    false_positives = [w for w in clean_words if w in unrecognized]
    # Misspelled words NOT flagged by hunspell are False Negatives
    false_negatives = [p for p in misspelled_pairs if p[0] not in unrecognized]
    
    det_metrics = compute_detection_metrics(
        total_clean=len(clean_words),
        false_positives=len(false_positives),
        total_misspelled=len(misspelled_pairs),
        false_negatives=len(false_negatives)
    )
    
    # 3. Run Suggestion / Correction Pass
    t0_sug = time.time()
    sug_metrics = {"top1": 0.0, "top3": 0.0, "top5": 0.0, "mrr": 0.0, "evaluated_count": 0}
    correction_drops = []
    
    if evaluate_suggestions and misspelled_pairs:
        rng = random.Random(seed)
        if sample_size and len(misspelled_pairs) > sample_size:
            sample_pairs = rng.sample(misspelled_pairs, sample_size)
        else:
            sample_pairs = misspelled_pairs
            
        words_to_suggest = [p[0] for p in sample_pairs]
        suggestions_map = run_hunspell_a_parallel(words_to_suggest, dict_base)
        
        eval_triplets = []
        for inp, gold in sample_pairs:
            sugs = suggestions_map.get(inp, [])
            eval_triplets.append((inp, gold, sugs))
            
            # Check if gold is in suggestions
            gold_norm = norm_space(gold)
            sugs_norm = [norm_space(s) for s in sugs]
            if not sugs_norm or sugs_norm[0] != gold_norm:
                correction_drops.append((inp, gold, sugs))
                
        sug_metrics = compute_suggestion_metrics(eval_triplets)
        
    t_sug = time.time() - t0_sug
    
    return {
        "metrics": {
            **det_metrics,
            **sug_metrics,
            "t_detection": t_det,
            "t_suggestion": t_sug,
            "total_clean": len(clean_words),
            "total_misspelled": len(misspelled_pairs),
        },
        "drops": {
            "false_positives": false_positives,
            "false_negatives": false_negatives,
            "correction_drops": correction_drops,
        }
    }
