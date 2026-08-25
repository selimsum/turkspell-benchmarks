import sys, os, csv, unicodedata, subprocess, io
from pathlib import Path

# Force UTF-8 output
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE = Path('c:/gemini/turkspell-benchmarks')
TURKSPELL_DIR = Path('c:/gemini/turkspell')
DATA_DIR = BASE / 'data'
TURKSPELL_BASE = str(TURKSPELL_DIR / 'tr')

def normalize_word(s):
    if not s:
        return ""
    s = unicodedata.normalize('NFC', s)
    s = s.replace('’', "'").replace('‘', "'")
    s = s.replace('I', 'ı').replace('İ', 'i').lower()
    return s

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
    return [r for r in rows if not is_suffix_stripped(r['gold'], r['input'])]

def hspell_l(words, dic, timeout=120):
    if not words:
        return set()
    result = subprocess.run(
        ['hunspell', '-d', dic, '-l'],
        input='\n'.join(words) + '\n',
        capture_output=True, text=True, encoding='utf-8', timeout=timeout
    )
    return {w.strip() for w in result.stdout.split('\n') if w.strip()}

def hspell_a(words, dic, timeout=180):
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
            input_w = parts[1] if len(parts) >= 2 else next(word_iter, None)
            sug_list = [s.strip() for s in ls[c+1:].split(',') if s.strip()] if c >= 0 else []
            if input_w: sugs[input_w] = sug_list
            else:
                w = next(word_iter, None)
                if w: sugs[w] = sug_list
        elif ls.startswith('#'):
            parts = ls.split()
            input_w = parts[1] if len(parts) >= 2 else next(word_iter, None)
            if input_w: sugs[input_w] = None
            else:
                w = next(word_iter, None)
                if w: sugs[w] = None
    return sugs

TEST_SETS = {
    'Mukayese V1 Clean': DATA_DIR / 'official_test_v1_clean.csv',
    'Mukayese V2 Clean': DATA_DIR / 'official_test_v2_clean.csv',
    'Official Turkspell Benchmark V2 (TDK + Dil Derneği)': DATA_DIR / 'benchmark_tdk_dd_v2.csv',
    'Official Turkspell Benchmark V2 (TDK-only)': DATA_DIR / 'benchmark_tdk_only_v2.csv',
}

out_file = BASE / 'mukayese_failures_report.txt'

with open(out_file, 'w', encoding='utf-8') as out:
    for set_name, set_path in TEST_SETS.items():
        out.write("=" * 100 + "\n")
        out.write(f"TURKSPELL FAILURES REPORT: {set_name.upper()}\n")
        out.write("=" * 100 + "\n\n")
        
        rows = load_test_set(set_path)
        inputs = [r['input'] for r in rows]
        golds = [r['gold'] for r in rows]
        
        unrecognized = hspell_l(inputs, TURKSPELL_BASE)
        unrecognized_norm = {normalize_word(w) for w in unrecognized}
        
        false_positives = []  # Valid gold words incorrectly flagged as misspelled
        false_negatives = []  # Misspelled inputs not flagged as misspelled
        misspelled_pairs = []
        
        for inp, gold in zip(inputs, golds):
            is_misspelled = (normalize_word(inp) != normalize_word(gold))
            is_flagged = (normalize_word(inp) in unrecognized_norm)
            
            if is_misspelled:
                misspelled_pairs.append((inp, gold))
                if not is_flagged:
                    false_negatives.append((inp, gold))
            else:
                if is_flagged:
                    false_positives.append(inp)
                    
        out.write(f"1. FALSE POSITIVES (Precision Drops - {len(false_positives)} words)\n")
        out.write("   Valid words that Turkspell incorrectly flagged as misspelled:\n")
        for w in sorted(set(false_positives)):
            out.write(f"     - {w}\n")
        out.write("\n")
        
        out.write(f"2. FALSE NEGATIVES (Recall Drops - {len(false_negatives)} words)\n")
        out.write("   Misspelled input words that Turkspell accepted as valid:\n")
        for inp_w, gold_w in sorted(set(false_negatives)):
            out.write(f"     - Input: '{inp_w}' | Expected (Gold): '{gold_w}'\n")
        out.write("\n")
        
        # Get correction suggestions for false negatives and a sample of misspelled pairs
        sug_inputs = [p[0] for p in misspelled_pairs[:200]]  # first 200 misspelled for suggestions
        sugs_map = hspell_a(sug_inputs, TURKSPELL_BASE)
        
        correction_failures = []
        for inp_w, gold_w in misspelled_pairs[:200]:
            sugs = sugs_map.get(inp_w)
            gold_norm = normalize_word(gold_w)
            sugs_norm = [normalize_word(s) for s in sugs] if sugs else []
            rank = sugs_norm.index(gold_norm) + 1 if gold_norm in sugs_norm else None
            if rank != 1:
                correction_failures.append((inp_w, gold_w, sugs, rank))
                
        out.write(f"3. CORRECTION FAILURES (Sample of 200 Typos - Top-1 Misses: {len(correction_failures)})\n")
        out.write("   Typos where Gold word was NOT the #1 suggestion:\n")
        for inp_w, gold_w, sugs, rank in sorted(correction_failures, key=lambda x: x[0]):
            rank_str = f"Rank #{rank}" if rank else "Not in top suggestions"
            sugs_str = ", ".join(sugs[:5]) if sugs else "None"
            out.write(f"     - Input: '{inp_w}' | Expected: '{gold_w}' | Result: {rank_str} | Suggestions: [{sugs_str}]\n")
        out.write("\n\n")

print("Failures extracted to mukayese_failures_report.txt")
