import sys, os, csv, time, random, unicodedata, subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

BASE = Path('c:/gemini/turkspell-benchmarks')
TURKSPELL_DIR = Path('c:/gemini/turkspell')
DATA_DIR = BASE / 'data'

sys.path.insert(0, str(BASE))
from benchmarks.run_complete_benchmark import benchmark_dict_on_set, load_test_set

TEST_SETS = {
    'Mukayese V1 Raw (official_test.csv)': DATA_DIR / 'official_test.csv',
    'Mukayese V1 Fixed (official_test_fixed.csv)': DATA_DIR / 'official_test_fixed.csv',
    'Mukayese V1 Clean (official_test_v1_clean.csv)': DATA_DIR / 'official_test_v1_clean.csv',
    'Mukayese V2 Raw (official_test_v2.csv)': DATA_DIR / 'official_test_v2.csv',
    'Mukayese V2 Fixed (official_test_v2_fixed.csv)': DATA_DIR / 'official_test_v2_fixed.csv',
    'Mukayese V2 Clean (official_test_v2_clean.csv)': DATA_DIR / 'official_test_v2_clean.csv',
}

DICTIONARIES = {
    'Turkspell':         str(TURKSPELL_DIR / 'tr'),
    'tdd-ai/hunspell-tr': str(BASE / 'external_dictionaries' / 'tdd-ai' / 'tr_TR'),
    'harunzafer':        str(BASE / 'external_dictionaries' / 'harunzafer' / 'tr_TR'),
    'selimsum':          str(BASE / 'external_dictionaries' / 'selimsum' / 'tr'),
    'vdemir':            str(BASE / 'external_dictionaries' / 'vdemir' / 'tr_TR'),
}

for set_name, set_path in TEST_SETS.items():
    print('=' * 110)
    print(f'RESULTS FOR {set_name.upper()}')
    print('=' * 110)
    rows = load_test_set(set_path)
    print(f'Pairs count: {len(rows)}')
    print(f"{'Dictionary':<22} | {'Prec (%)':<9} | {'Rec (%)':<9} | {'F1 (%)':<9} | {'Top-1 (%)':<10} | {'Top-3 (%)':<10} | {'Top-5 (%)':<10} | {'MRR':<7}")
    print('-' * 110)
    for dict_name, dic_base in DICTIONARIES.items():
        metrics = benchmark_dict_on_set(dic_base, rows)
        print(f"{dict_name:<22} | {metrics['precision']:<9.2f} | {metrics['recall']:<9.2f} | {metrics['f1']:<9.2f} | {metrics['top1']:<10.2f} | {metrics['top3']:<10.2f} | {metrics['top5']:<10.2f} | {metrics['mrr']:<7.3f}")
    print()
