import os
import sys
import csv
import time
import subprocess
import random
import unicodedata
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

# Force UTF-8 output
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Root of turkspell-benchmarks repo
BASE = Path(__file__).parent.parent
# Sibling turkspell repo (where the compiled dictionary lives)
TURKSPELL_DIR = BASE.parent / 'turkspell'

DATA_DIR = BASE / 'data'

TEST_SETS = {
    'Mukayese Benchmark Test V1 (Clean)': DATA_DIR / 'official_test_v1_clean.csv',
    'Mukayese Benchmark Test V2 (Clean)': DATA_DIR / 'official_test_v2_clean.csv',
    'Turkspell Benchmark V1 (Collision-Filtered)': DATA_DIR / 'turkspell_benchmark_v1.csv',
    'Official Turkspell Benchmark V1 (TDK-only)': DATA_DIR / 'benchmark_tdk_only_v1.csv',
    'Official Turkspell Benchmark V1 (TDK + Dil Derneği)': DATA_DIR / 'benchmark_tdk_dd_v1.csv',
    'Official Turkspell Benchmark V2 (TDK-only)': DATA_DIR / 'benchmark_tdk_only_v2.csv',
    'Official Turkspell Benchmark V2 (TDK + Dil Derneği)': DATA_DIR / 'benchmark_tdk_dd_v2.csv',
}

DICTIONARIES = {
    'Turkspell':         str(TURKSPELL_DIR / 'tr'),
    'tdd-ai/hunspell-tr': str(BASE / 'external_dictionaries' / 'tdd-ai' / 'tr_TR'),
    'harunzafer':        str(BASE / 'external_dictionaries' / 'harunzafer' / 'tr_TR'),
    'selimsum':          str(BASE / 'external_dictionaries' / 'selimsum' / 'tr'),
    'vdemir':            str(BASE / 'external_dictionaries' / 'vdemir' / 'tr_TR'),
}

SEED = 42
SAMPLE_SIZE = 1000  # Number of misspelled words to sample for suggestion/correction accuracy

# Check which dictionaries are actually available
AVAILABLE_DICTS = {}
for name, dic_base in DICTIONARIES.items():
    aff = Path(dic_base + '.aff')
    dic = Path(dic_base + '.dic')
    if aff.exists() and dic.exists():
        AVAILABLE_DICTS[name] = dic_base
    else:
        print(f"Skipping {name} (files not found: {dic_base}.aff/.dic)")

def is_suffix_stripped(gold, inp):
    if "'" in gold:
        parts = gold.split("'", 1)
        if inp == parts[0]:
            return True
    if "’" in gold:
        parts = gold.split("’", 1)
        if inp == parts[0]:
            return True
    return False

def load_test_set(path):
    rows = []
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
    
    # Filter out suffix stripped rows
    filtered_rows = [r for r in rows if not is_suffix_stripped(r['gold'], r['input'])]
    return filtered_rows

def hspell_l(words, dic, timeout=120):
    """Run hunspell -l on words list and return a set of unrecognized words."""
    if not words:
        return set()
    result = subprocess.run(
        ['hunspell', '-d', dic, '-l'],
        input='\n'.join(words) + '\n',
        capture_output=True, text=True, encoding='utf-8', timeout=timeout
    )
    return {w.strip() for w in result.stdout.split('\n') if w.strip()}

def hspell_chunk_a(words, dic, timeout=180):
    """Run hunspell -a on a chunk of words and return suggestion mapping robustly."""
    if not words:
        return {}
    result = subprocess.run(
        ['hunspell', '-d', dic, '-a'],
        input='\n'.join(words) + '\n',
        capture_output=True, text=True, encoding='utf-8', timeout=timeout
    )
    sugs = {}
    word_iter = iter(words)
    for line in result.stdout.split('\n'):
        ls = line.strip()
        if not ls or ls.startswith('@'):
            continue
        if ls[0] in ('*', '+', '-'):
            w = next(word_iter, None)
            if w: sugs[w] = []
        elif ls.startswith('&'):
            c = ls.find(':')
            parts = ls[:c].split() if c >= 0 else ls.split()
            # Extract input word explicitly if present (format: & word count offset: sugs)
            input_w = parts[1] if len(parts) >= 2 else next(word_iter, None)
            sug_list = [s.strip() for s in ls[c+1:].split(',') if s.strip()] if c >= 0 else []
            if input_w:
                sugs[input_w] = sug_list
            else:
                w = next(word_iter, None)
                if w: sugs[w] = sug_list
        elif ls.startswith('#'):
            parts = ls.split()
            input_w = parts[1] if len(parts) >= 2 else next(word_iter, None)
            if input_w:
                sugs[input_w] = None
            else:
                w = next(word_iter, None)
                if w: sugs[w] = None
    return sugs

def run_suggestions_parallel(words, dic, chunk_size=200, max_workers=8):
    """Run suggestions in parallel with optimized chunk size."""
    chunks = [words[i:i + chunk_size] for i in range(0, len(words), chunk_size)]
    results = {}
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(hspell_chunk_a, chunk, dic): chunk for chunk in chunks}
        for future in futures:
            try:
                chunk_res = future.result()
                results.update(chunk_res)
            except Exception as e:
                print(f"  Warning: Suggestion chunk timed out or failed: {e}")
                
    return results

def calculate_metrics(true_labels, predicted_labels):
    tp = sum(1 for t, p in zip(true_labels, predicted_labels) if t == 1 and p == 1)
    fp = sum(1 for t, p in zip(true_labels, predicted_labels) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(true_labels, predicted_labels) if t == 1 and p == 0)
    tn = sum(1 for t, p in zip(true_labels, predicted_labels) if t == 0 and p == 0)
    
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    
    return precision, recall, f1

def normalize_word(s):
    if not s:
        return ""
    s = unicodedata.normalize('NFC', s)
    s = s.replace('’', "'").replace('‘', "'")
    s = s.replace('I', 'ı').replace('İ', 'i').lower()
    return s

def benchmark_dict_on_set(dic_base, rows, dict_name=None, set_name=None):
    inputs = [r['input'] for r in rows]
    golds = [r['gold'] for r in rows]
    
    # 1. Detection on ALL words (extremely fast using hunspell -l)
    t_det_start = time.time()
    unrecognized = hspell_l(inputs, dic_base)
    # Also normalize unrecognized set keys
    unrecognized_norm = {normalize_word(w) for w in unrecognized}
    t_det = time.time() - t_det_start
    
    true_labels = []
    predicted_labels = []
    misspelled_pairs = []
    
    precision_drops = []
    recall_drops = []
    
    for inp, gold in zip(inputs, golds):
        is_misspelled = (normalize_word(inp) != normalize_word(gold))
        is_flagged = 1 if normalize_word(inp) in unrecognized_norm else 0
        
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
    
    # 2. Correction accuracy on a sample of misspelled words
    # Filter to actual misspelled words
    rng = random.Random(SEED)
    sample_pairs = rng.sample(misspelled_pairs, min(SAMPLE_SIZE, len(misspelled_pairs)))
    sample_inputs = [p[0] for p in sample_pairs]
    
    t_sug_start = time.time()
    sugs_map = run_suggestions_parallel(sample_inputs, dic_base, chunk_size=50, max_workers=12)
    t_sug = time.time() - t_sug_start
    
    top1_correct = 0
    top3_correct = 0
    top5_correct = 0
    mrr_sum = 0.0
    evaluated = 0
    correction_drops = []
    
    for inp, gold in sample_pairs:
        sugs = sugs_map.get(inp)
        if sugs is not None:
            evaluated += 1
            gold_norm = normalize_word(gold)
            sugs_norm = [normalize_word(s) for s in sugs]
            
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
                 
    top1_acc = (top1_correct / evaluated) if evaluated > 0 else 0.0
    top3_acc = (top3_correct / evaluated) if evaluated > 0 else 0.0
    top5_acc = (top5_correct / evaluated) if evaluated > 0 else 0.0
    mrr = (mrr_sum / evaluated) if evaluated > 0 else 0.0
    
    # Save drops if dictionary is Turkspell
    if dict_name == 'Turkspell':
        drops_file_path = BASE / 'turkspell_drops_report.txt'
        with open(drops_file_path, 'a', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write(f"TEST SET: {set_name}\n")
            f.write("=" * 80 + "\n\n")
            
            f.write(f"--- Error Detection Precision (%) Drops (False Positives: {len(precision_drops)} words) ---\n")
            f.write("Correct words that were incorrectly flagged as misspelled:\n")
            for w in sorted(set(precision_drops)):
                f.write(f"  - {w}\n")
            f.write("\n")
            
            f.write(f"--- Error Detection Recall (%) Drops (False Negatives: {len(recall_drops)} words) ---\n")
            f.write("Misspelled words that were not flagged as misspelled:\n")
            for inp_w, gold_w in sorted(set(recall_drops)):
                f.write(f"  - Input: '{inp_w}' | Expected (Gold): '{gold_w}'\n")
            f.write("\n")
            
            f.write(f"--- Error Detection F1 (%) Drops (Both False Positives and False Negatives) ---\n")
            f.write(f"Total False Positives: {len(precision_drops)}\n")
            f.write(f"Total False Negatives: {len(recall_drops)}\n")
            f.write("See above lists for specific words causing these drops.\n\n")
            
            f.write(f"--- Error Correction Accuracy (%) Drops (Failed Corrections: {len(correction_drops)} words) ---\n")
            f.write("Misspelled words where the correct suggestion was not returned:\n")
            for inp_w, gold_w, sugs in sorted(correction_drops, key=lambda x: x[0]):
                sugs_str = ", ".join(sugs) if sugs else "None"
                f.write(f"  - Input: '{inp_w}' | Expected (Gold): '{gold_w}' | Suggestions Returned: [{sugs_str}]\n")
            f.write("\n\n")

    return {
        'precision': precision * 100,
        'recall': recall * 100,
        'f1': f1 * 100,
        'top1': top1_acc * 100,
        'top3': top3_acc * 100,
        'top5': top5_acc * 100,
        'mrr': mrr,
        't_detection': t_det,
        't_suggestion': t_sug
    }

def main():
    print("Available dictionaries:", list(AVAILABLE_DICTS.keys()))
    print("Test sets:", list(TEST_SETS.keys()))
    print(f"Sampling {SAMPLE_SIZE} misspelled words for correction accuracy evaluation (seed={SEED}).")
    
    # Initialize/clear the drops report file (.txt)
    drops_file_path = BASE / 'turkspell_drops_report.txt'
    with open(drops_file_path, 'w', encoding='utf-8') as f:
        f.write("TURKSPELL BENCHMARK DROPS REPORT\n")
        f.write("===============================\n\n")
    
    all_results = {}
    
    for set_name, set_path in TEST_SETS.items():
        if not set_path.exists():
            print(f"Skipping {set_name} (file {set_path} not found)")
            continue
            
        print(f"\nEvaluating on {set_name}...")
        rows = load_test_set(set_path)
        print(f"Loaded {len(rows)} test pairs.")
        
        all_results[set_name] = {}
        
        for dict_name, dic_base in AVAILABLE_DICTS.items():
            t0 = time.time()
            metrics = benchmark_dict_on_set(dic_base, rows, dict_name=dict_name, set_name=set_name)
            elapsed = time.time() - t0
            print(f"  {dict_name:20} done in {elapsed:5.1f}s | Prec: {metrics['precision']:.2f}% | Rec: {metrics['recall']:.2f}% | F1: {metrics['f1']:.2f}% | Top-1: {metrics['top1']:.2f}% | Top-3: {metrics['top3']:.2f}% | Top-5: {metrics['top5']:.2f}% | MRR: {metrics['mrr']:.3f}")
            all_results[set_name][dict_name] = metrics

    # Format and print final comparison tables
    for set_name, results in all_results.items():
        print("\n" + "=" * 120)
        print(f"RESULTS FOR {set_name.upper()}")
        print("=" * 120)
        print(f"{'Dictionary':<22} | {'Prec (%)':<10} | {'Rec (%)':<10} | {'F1 (%)':<10} | {'Top-1 (%)':<10} | {'Top-3 (%)':<10} | {'Top-5 (%)':<10} | {'MRR':<8}")
        print("-" * 120)
        for dict_name, metrics in results.items():
            print(f"{dict_name:<22} | {metrics['precision']:<10.2f} | {metrics['recall']:<10.2f} | {metrics['f1']:<10.2f} | {metrics['top1']:<10.2f} | {metrics['top3']:<10.2f} | {metrics['top5']:<10.2f} | {metrics['mrr']:<8.3f}")

    print(f"\nDetailed Turkspell failure report saved to: {drops_file_path}")

if __name__ == '__main__':
    main()
