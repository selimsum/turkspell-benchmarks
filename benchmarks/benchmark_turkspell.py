# -*- coding: utf-8 -*-
"""
Turkspell v4 benchmark.

Runs the two V4 test sets (TDK-only and TDK + Dil Derneği) against the
Turkspell dictionary and writes:
  - a detailed failure/drops report  → turkspell_v4_drops_report.txt
  - a concise summary table to stdout

The external dictionaries are intentionally excluded — their results
only change when the benchmark source data changes, not on every
Turkspell update.
"""

import os
import sys
import csv
import time
import subprocess
import random
import unicodedata
import io
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

# Force UTF-8 output on Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE = Path(__file__).parent.parent                         # turkspell-benchmarks/
TURKSPELL_DIR = BASE.parent / 'turkspell'                   # sibling turkspell/ repo
DATA_DIR = BASE / 'data'

DICT_BASE = str(TURKSPELL_DIR / 'tr')                       # tr.aff / tr.dic

TEST_SETS = {
    'Official Turkspell Benchmark V4 (TDK-only)':           DATA_DIR / 'benchmark_tdk_only_v4.csv',
    'Official Turkspell Benchmark V4 (TDK + Dil Derneği)':  DATA_DIR / 'benchmark_tdk_dd_v4.csv',
}

SEED = 42
SAMPLE_SIZE = 1000   # misspelled words sampled for correction-accuracy evaluation

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def normalize_word(s: str) -> str:
    if not s:
        return ''
    s = unicodedata.normalize('NFC', s)
    s = s.replace('\u2018', "'").replace('\u2019', "'")
    s = s.replace('I', 'ı').replace('İ', 'i').lower()
    return s


def is_suffix_stripped(gold: str, inp: str) -> bool:
    """Return True when *inp* is just the root of an apostrophe-suffixed *gold*."""
    for apos in ("'", '\u2019'):
        if apos in gold:
            if inp == gold.split(apos, 1)[0]:
                return True
    return False


def load_test_set(path: Path) -> list[dict]:
    rows: list[dict] = []
    with open(path, encoding='utf-8') as f:
        first_line = f.readline()
        f.seek(0)
        if 'gold' in first_line or 'input' in first_line:
            reader = csv.DictReader(f)
            rows = list(reader)
        else:
            reader = csv.reader(f)
            for parts in reader:
                if len(parts) >= 2:
                    rows.append({'gold': parts[0].strip(), 'input': parts[1].strip()})

    return [r for r in rows if not is_suffix_stripped(r['gold'], r['input'])]


def hspell_l(words: list[str], dic: str, timeout: int = 120) -> set[str]:
    """Return the set of words hunspell does not recognise."""
    if not words:
        return set()
    result = subprocess.run(
        ['hunspell', '-d', dic, '-l'],
        input='\n'.join(words) + '\n',
        capture_output=True, text=True, encoding='utf-8', timeout=timeout
    )
    return {w.strip() for w in result.stdout.split('\n') if w.strip()}


def hspell_chunk_a(words: list[str], dic: str, timeout: int = 180) -> dict:
    """Run hunspell -a on a chunk and return a {word: [suggestions]} mapping."""
    if not words:
        return {}
    result = subprocess.run(
        ['hunspell', '-d', dic, '-a'],
        input='\n'.join(words) + '\n',
        capture_output=True, text=True, encoding='utf-8', timeout=timeout
    )
    sugs: dict = {}
    word_iter = iter(words)
    for line in result.stdout.split('\n'):
        ls = line.strip()
        if not ls or ls.startswith('@'):
            continue
        if ls[0] in ('*', '+', '-'):
            w = next(word_iter, None)
            if w:
                sugs[w] = []
        elif ls.startswith('&'):
            c = ls.find(':')
            parts = ls[:c].split() if c >= 0 else ls.split()
            input_w = parts[1] if len(parts) >= 2 else next(word_iter, None)
            sug_list = [s.strip() for s in ls[c + 1:].split(',') if s.strip()] if c >= 0 else []
            if input_w:
                sugs[input_w] = sug_list
            else:
                w = next(word_iter, None)
                if w:
                    sugs[w] = sug_list
        elif ls.startswith('#'):
            parts = ls.split()
            input_w = parts[1] if len(parts) >= 2 else next(word_iter, None)
            if input_w:
                sugs[input_w] = None
            else:
                w = next(word_iter, None)
                if w:
                    sugs[w] = None
    return sugs


def run_suggestions_parallel(words: list[str], dic: str,
                              chunk_size: int = 50, max_workers: int = 12) -> dict:
    chunks = [words[i:i + chunk_size] for i in range(0, len(words), chunk_size)]
    results: dict = {}
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(hspell_chunk_a, chunk, dic): chunk for chunk in chunks}
        for future in futures:
            try:
                results.update(future.result())
            except Exception as e:
                print(f'  Warning: suggestion chunk failed: {e}')
    return results


def calculate_metrics(true_labels: list[int], predicted_labels: list[int]) -> tuple:
    tp = sum(1 for t, p in zip(true_labels, predicted_labels) if t == 1 and p == 1)
    fp = sum(1 for t, p in zip(true_labels, predicted_labels) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(true_labels, predicted_labels) if t == 1 and p == 0)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1        = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    return precision, recall, f1

# ---------------------------------------------------------------------------
# Core benchmark function
# ---------------------------------------------------------------------------

def benchmark_on_set(dic_base: str, rows: list[dict], set_name: str) -> dict:
    inputs = [r['input'] for r in rows]
    golds  = [r['gold']  for r in rows]

    # --- Detection (hunspell -l) ---
    t_det_start = time.time()
    unrecognized_norm = {normalize_word(w) for w in hspell_l(inputs, dic_base)}
    t_det = time.time() - t_det_start

    true_labels:      list[int] = []
    predicted_labels: list[int] = []
    misspelled_pairs: list[tuple] = []
    precision_drops:  list[str]  = []
    recall_drops:     list[tuple] = []

    for inp, gold in zip(inputs, golds):
        is_misspelled = normalize_word(inp) != normalize_word(gold)
        is_flagged    = 1 if normalize_word(inp) in unrecognized_norm else 0

        if is_misspelled:
            true_labels.append(1)
            misspelled_pairs.append((inp, gold))
            if not is_flagged:
                recall_drops.append((inp, gold))
        else:
            true_labels.append(0)
            if is_flagged:
                precision_drops.append(inp)

        predicted_labels.append(is_flagged)

    precision, recall, f1 = calculate_metrics(true_labels, predicted_labels)

    # --- Correction accuracy (hunspell -a on a sample) ---
    rng = random.Random(SEED)
    sample_pairs  = rng.sample(misspelled_pairs, min(SAMPLE_SIZE, len(misspelled_pairs)))
    sample_inputs = [p[0] for p in sample_pairs]

    t_sug_start = time.time()
    sugs_map = run_suggestions_parallel(sample_inputs, dic_base)
    t_sug = time.time() - t_sug_start

    top1_correct = top3_correct = top5_correct = 0
    mrr_sum = 0.0
    evaluated = 0
    correction_drops: list[tuple] = []

    for inp, gold in sample_pairs:
        sugs = sugs_map.get(inp)
        if sugs is not None:
            evaluated += 1
            gold_norm  = normalize_word(gold)
            sugs_norm  = [normalize_word(s) for s in sugs]

            rank = None
            if gold_norm in sugs_norm:
                rank = sugs_norm.index(gold_norm) + 1
                mrr_sum += 1.0 / rank

            if rank == 1:
                top1_correct += 1
            if rank is not None and rank <= 3:
                top3_correct += 1
            if rank is not None and rank <= 5:
                top5_correct += 1

            if rank != 1:
                correction_drops.append((inp, gold, sugs))
        else:
            correction_drops.append((inp, gold, []))

    top1_acc = top1_correct / evaluated if evaluated > 0 else 0.0
    top3_acc = top3_correct / evaluated if evaluated > 0 else 0.0
    top5_acc = top5_correct / evaluated if evaluated > 0 else 0.0
    mrr      = mrr_sum      / evaluated if evaluated > 0 else 0.0

    return {
        'precision':     precision * 100,
        'recall':        recall    * 100,
        'f1':            f1        * 100,
        'top1':          top1_acc  * 100,
        'top3':          top3_acc  * 100,
        'top5':          top5_acc  * 100,
        'mrr':           mrr,
        't_detection':   t_det,
        't_suggestion':  t_sug,
        # drops for the report
        '_precision_drops':  precision_drops,
        '_recall_drops':     recall_drops,
        '_correction_drops': correction_drops,
    }

# ---------------------------------------------------------------------------
# Report writer
# ---------------------------------------------------------------------------

def write_drops_report(report_path: Path, set_name: str, metrics: dict) -> None:
    pd = metrics['_precision_drops']
    rd = metrics['_recall_drops']
    cd = metrics['_correction_drops']

    with open(report_path, 'a', encoding='utf-8') as f:
        f.write('=' * 80 + '\n')
        f.write(f'TEST SET: {set_name}\n')
        f.write('=' * 80 + '\n\n')

        f.write(f'--- Precision drops — False Positives ({len(pd)} words) ---\n')
        f.write('Correct words incorrectly flagged as misspelled:\n')
        for w in sorted(set(pd)):
            f.write(f'  - {w}\n')
        f.write('\n')

        f.write(f'--- Recall drops — False Negatives ({len(rd)} words) ---\n')
        f.write('Misspelled words that were NOT flagged:\n')
        for inp_w, gold_w in sorted(set(rd)):
            f.write(f"  - Input: '{inp_w}' | Expected: '{gold_w}'\n")
        f.write('\n')

        f.write(f'--- Correction drops ({len(cd)} words, sampled) ---\n')
        f.write('Misspelled words where the correct suggestion was not ranked first:\n')
        for inp_w, gold_w, sugs in sorted(cd, key=lambda x: x[0]):
            sugs_str = ', '.join(sugs) if sugs else 'None'
            f.write(f"  - Input: '{inp_w}' | Expected: '{gold_w}' | Got: [{sugs_str}]\n")
        f.write('\n\n')

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    # Verify the Turkspell dictionary is present
    aff_path = Path(DICT_BASE + '.aff')
    dic_path = Path(DICT_BASE + '.dic')
    if not aff_path.exists() or not dic_path.exists():
        print(f'ERROR: Turkspell dictionary not found at {DICT_BASE}.aff / .dic')
        print(f'Expected sibling repo at: {TURKSPELL_DIR}')
        sys.exit(1)

    aff_mb = aff_path.stat().st_size / 1024 / 1024
    dic_mb = dic_path.stat().st_size / 1024 / 1024
    print(f'Turkspell dictionary: {DICT_BASE}')
    print(f'  .aff  {aff_mb:.2f} MB   .dic  {dic_mb:.2f} MB   total  {aff_mb + dic_mb:.2f} MB')
    print(f'  Sampling up to {SAMPLE_SIZE} misspelled words for correction accuracy (seed={SEED}).\n')

    # Clear / initialise the drops report
    drops_path = BASE / 'turkspell_v4_drops_report.txt'
    with open(drops_path, 'w', encoding='utf-8') as f:
        f.write('TURKSPELL V4 BENCHMARK DROPS REPORT\n')
        f.write('====================================\n\n')

    all_results: dict = {}

    for set_name, set_path in TEST_SETS.items():
        if not set_path.exists():
            print(f'Skipping (file not found): {set_path.name}')
            continue

        rows = load_test_set(set_path)
        print(f'[{set_name}]  {len(rows)} pairs loaded')

        t0      = time.time()
        metrics = benchmark_on_set(DICT_BASE, rows, set_name)
        elapsed = time.time() - t0

        print(
            f'  Prec {metrics["precision"]:.2f}%  '
            f'Rec {metrics["recall"]:.2f}%  '
            f'F1 {metrics["f1"]:.2f}%  |  '
            f'Top-1 {metrics["top1"]:.2f}%  '
            f'Top-3 {metrics["top3"]:.2f}%  '
            f'Top-5 {metrics["top5"]:.2f}%  '
            f'MRR {metrics["mrr"]:.3f}  |  '
            f'{elapsed:.1f}s'
        )

        write_drops_report(drops_path, set_name, metrics)
        all_results[set_name] = metrics

    # ------------------------------------------------------------------
    # Summary table
    # ------------------------------------------------------------------
    W = 48   # set-name column width
    print('\n' + '=' * 120)
    print('TURKSPELL V4 — SUMMARY')
    print('=' * 120)
    print(
        f'{"Test Set":<{W}} | {"Prec (%)":<9} | {"Rec (%)":<9} | '
        f'{"F1 (%)":<9} | {"Top-1 (%)":<10} | {"Top-3 (%)":<10} | '
        f'{"Top-5 (%)":<10} | {"MRR":<7}'
    )
    print('-' * 120)
    for set_name, m in all_results.items():
        display = set_name if len(set_name) <= W else set_name[:W - 1] + '…'
        print(
            f'{display:<{W}} | {m["precision"]:<9.2f} | {m["recall"]:<9.2f} | '
            f'{m["f1"]:<9.2f} | {m["top1"]:<10.2f} | {m["top3"]:<10.2f} | '
            f'{m["top5"]:<10.2f} | {m["mrr"]:<7.3f}'
        )

    print(f'\nDetailed drops report saved to: {drops_path}')


if __name__ == '__main__':
    main()
