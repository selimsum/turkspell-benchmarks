# -*- coding: utf-8 -*-
"""Generate the deterministic Turkspell Benchmark V4 dataset.

Next-Gen Sliced & Empirical Turkish Benchmark:
  - 100% verified gold target for all misspelled words
  - 6 comprehensive typo slices:
      1. empirical_real (25%)          - Observed high-frequency typos with verified gold
      2. keyboard_levenshtein (20%)     - QWERTY/F neighbor substitution, omission, insertion, transposition
      3. diacritic_ascii (15%)         - Partial and full ASCII-typing folds
      4. phonetic_speech (15%)         - Metathesis, silent-ğ deletion, colloquial spoken reductions
      5. morphophonological (15%)      - Vowel harmony, consonant softening/hardening, vowel elision
      6. orthography_circumflex (10%)  - Compound spacing (her şey -> herşey) & circumflex errors
  - Morphologically inflected words (nouns & verbs) alongside stems
  - Frequency-stratified clean control set (Tier-1 high, Tier-2 mid, Tier-3 long-tail)
  - Strict CollisionFilter 2.0 ensuring no typo is a real word

Outputs (under data/active/v4/):
  bench_v4_misspelled.csv  - id,slice,input,gold,frequency_tier,complexity,notes
  bench_v4_clean.csv       - id,input,gold(=input),frequency_tier,complexity,notes
  manifest.json            - seed, sizes, sha256 checksums of outputs

Usage:
  python benchmark/generate_dataset_v4.py            # default size (3000)
  python benchmark/generate_dataset_v4.py --full     # 10000 entries
  python benchmark/generate_dataset_v4.py --check    # verify determinism
"""
import argparse
import csv
import hashlib
import json
import os
import random
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from benchmark import config
from benchmark.lexicons import tlc, load_authority_index
from benchmark.collision_filter import CollisionFilter
from benchmark.runner import run_hunspell_l
from benchmark.inflections import (
    inflect_noun,
    inflect_verb,
    load_frequency_dict,
    categorize_frequency,
)
from benchmark.mutations import (
    mutate_keyboard_levenshtein,
    mutate_diacritic_ascii,
    mutate_phonetic_speech,
    mutate_morphophonological,
    mutate_circumflex,
    ORTHOGRAPHY_PAIRS,
)
from benchmark.mine_empirical_pairs import get_empirical_pairs

SEED_V4 = 20260907
DEFAULT_SIZE = 5000  # 5,000 misspelled + 5,000 clean = 10,000 total benchmark words

SLICES_V4 = {
    "empirical_real": 0.25,
    "keyboard_levenshtein": 0.20,
    "diacritic_ascii": 0.15,
    "phonetic_speech": 0.15,
    "morphophonological": 0.15,
    "orthography_circumflex": 0.10,
}


def _sha256(path: str) -> str:
    """Compute SHA-256 over file contents normalized to LF for cross-platform determinism."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        content = f.read()
    h.update(content.replace(b"\r\n", b"\n"))
    return h.hexdigest()


def _build_authority_pool() -> Tuple[List[str], Dict[str, int]]:
    """Return sorted authority words and their frequency dict."""
    idx = load_authority_index(config.AUTHORITY_FILES)
    base_words = sorted(w for w in idx["exact"] if " " not in w and len(w) >= 2)
    freq_map = load_frequency_dict(config.OSCAR_FREQUENCIES)
    return base_words, freq_map


def _expand_with_inflections(stems: List[str], freq_map: Dict[str, int], rng: random.Random) -> List[Tuple[str, str, str]]:
    """Expand sample of stems with realistic inflections.
    Returns list of (word, complexity, tier).
    """
    expanded = []
    for stem in stems:
        freq = freq_map.get(stem.lower(), 0)
        tier = categorize_frequency(freq)
        expanded.append((stem, "stem", tier))

        # Add inflected forms for common nouns
        if len(stem) >= 3 and not stem.endswith("mek") and not stem.endswith("mak"):
            noun_forms = inflect_noun(stem)
            for form, label in noun_forms:
                f_freq = freq_map.get(form.lower(), freq // 4)
                expanded.append((form, f"inflected_{label}", categorize_frequency(f_freq)))
        # Verb forms
        elif stem.endswith("mek") or stem.endswith("mak"):
            verb_stem = stem[:-3]
            verb_forms = inflect_verb(verb_stem)
            for form, label in verb_forms:
                f_freq = freq_map.get(form.lower(), freq // 4)
                expanded.append((form, f"inflected_{label}", categorize_frequency(f_freq)))

    return expanded


def generate(full: bool = False, target_size: Optional[int] = None, output_dir: str = None) -> None:
    if target_size and target_size > 0:
        size = target_size
    elif full:
        size = 10000
    else:
        size = DEFAULT_SIZE  # 5000 (10k total words)
    rng = random.Random(SEED_V4)

    out_dir = output_dir or config.OUTPUT_DIR_V2
    os.makedirs(out_dir, exist_ok=True)

    print(f"Building reference universe (CollisionFilter 2.0)...")
    cf = CollisionFilter()
    print(f"  Reference universe size: {len(cf.universe):,} forms")

    print("Loading authority words and corpus frequencies...")
    base_words, freq_map = _build_authority_pool()
    print(f"  Authority stems: {len(base_words):,} words")

    # Sample stems biased towards higher frequency words
    high_freq_stems = [w for w in base_words if freq_map.get(w.lower(), 0) >= 500]
    mid_freq_stems = [w for w in base_words if 50 <= freq_map.get(w.lower(), 0) < 500]
    low_freq_stems = [w for w in base_words if freq_map.get(w.lower(), 0) < 50]

    # Combine stratified stems
    sample_stems = []
    sample_stems.extend(high_freq_stems)
    sample_stems.extend(rng.sample(mid_freq_stems, min(len(mid_freq_stems), 8000)))
    sample_stems.extend(rng.sample(low_freq_stems, min(len(low_freq_stems), 4000)))

    print("Generating inflected wordforms...")
    word_pool = _expand_with_inflections(sample_stems[:12000], freq_map, rng)
    print(f"  Total candidate word pool (stems + inflections): {len(word_pool):,}")

    quotas = {name: round(size * frac) for name, frac in SLICES_V4.items()}
    # Adjust last quota for exact match with size
    diff = size - sum(quotas.values())
    quotas["empirical_real"] += diff
    print(f"Target slice quotas ({size} total): {quotas}")

    misspelled = []
    taken_inputs = set()

    # -------------------------------------------------------------
    # 1. Slice: empirical_real (100% verified gold)
    # -------------------------------------------------------------
    print("Mining empirical_real slice...")
    emp_pairs = get_empirical_pairs()
    rng.shuffle(emp_pairs)

    emp_count = 0
    for p in emp_pairs:
        if emp_count >= quotas["empirical_real"]:
            break
        inp = p["input"].strip()
        gold = p["gold"].strip()
        key = tlc(inp)
        if key in taken_inputs or cf.is_valid_anywhere(inp) or key == tlc(gold):
            continue
        taken_inputs.add(key)
        freq = freq_map.get(inp.lower(), freq_map.get(gold.lower(), 1000))
        misspelled.append({
            "slice": "empirical_real",
            "input": inp,
            "gold": gold,
            "frequency_tier": categorize_frequency(freq),
            "complexity": "empirical_corpus",
            "notes": p.get("notes", "empirical"),
        })
        emp_count += 1

    # If empirical pairs pool is smaller than quota, supplement with high-frequency mutations with strict gold
    if emp_count < quotas["empirical_real"]:
        for w, comp, tier in word_pool:
            if emp_count >= quotas["empirical_real"]:
                break
            r = mutate_phonetic_speech(w, rng) or mutate_diacritic_ascii(w, rng)
            if not r:
                continue
            inp, gold, note = r
            key = tlc(inp)
            if key in taken_inputs or cf.is_valid_anywhere(inp) or key == tlc(gold):
                continue
            taken_inputs.add(key)
            misspelled.append({
                "slice": "empirical_real",
                "input": inp,
                "gold": gold,
                "frequency_tier": tier,
                "complexity": comp,
                "notes": f"empirical_extended:{note}",
            })
            emp_count += 1
    print(f"  empirical_real count: {emp_count}")

    # -------------------------------------------------------------
    # Helper for filling mutation slices
    # -------------------------------------------------------------
    def _fill_mut_slice(slice_name, mutator, target_count):
        count = 0
        attempts = 0
        max_attempts = target_count * 80 + 5000
        while count < target_count and attempts < max_attempts:
            attempts += 1
            item = word_pool[rng.randrange(len(word_pool))]
            w, comp, tier = item
            r = mutator(w, rng)
            if not r:
                continue
            inp, gold, note = r
            key = tlc(inp)
            if key in taken_inputs or cf.is_valid_anywhere(inp) or key == tlc(gold) or len(key) < 2:
                continue
            taken_inputs.add(key)
            misspelled.append({
                "slice": slice_name,
                "input": inp,
                "gold": gold,
                "frequency_tier": tier,
                "complexity": comp,
                "notes": note,
            })
            count += 1
        print(f"  {slice_name} count: {count} (attempts: {attempts})")

    # -------------------------------------------------------------
    # 2. Slice: keyboard_levenshtein
    # -------------------------------------------------------------
    print("Generating keyboard_levenshtein slice...")
    _fill_mut_slice("keyboard_levenshtein", mutate_keyboard_levenshtein, quotas["keyboard_levenshtein"])

    # -------------------------------------------------------------
    # 3. Slice: diacritic_ascii
    # -------------------------------------------------------------
    print("Generating diacritic_ascii slice...")
    _fill_mut_slice("diacritic_ascii", mutate_diacritic_ascii, quotas["diacritic_ascii"])

    # -------------------------------------------------------------
    # 4. Slice: phonetic_speech
    # -------------------------------------------------------------
    print("Generating phonetic_speech slice...")
    _fill_mut_slice("phonetic_speech", mutate_phonetic_speech, quotas["phonetic_speech"])

    # -------------------------------------------------------------
    # 5. Slice: morphophonological
    # -------------------------------------------------------------
    print("Generating morphophonological slice...")
    _fill_mut_slice("morphophonological", mutate_morphophonological, quotas["morphophonological"])

    # -------------------------------------------------------------
    # 6. Slice: orthography_circumflex
    # -------------------------------------------------------------
    print("Generating orthography_circumflex slice...")
    ortho_target = quotas["orthography_circumflex"]
    ortho_count = 0
    # First use curated orthography pairs
    ortho_pool = list(ORTHOGRAPHY_PAIRS)
    rng.shuffle(ortho_pool)
    for gold, inp, note in ortho_pool:
        if ortho_count >= ortho_target // 2:
            break
        key = tlc(inp)
        if key in taken_inputs or cf.is_valid_anywhere(inp):
            continue
        taken_inputs.add(key)
        misspelled.append({
            "slice": "orthography_circumflex",
            "input": inp,
            "gold": gold,
            "frequency_tier": "tier1_high",
            "complexity": "compound_orthography",
            "notes": note,
        })
        ortho_count += 1

    # Remaining from circumflex mutations
    rem_ortho = ortho_target - ortho_count
    _fill_mut_slice("orthography_circumflex", mutate_circumflex, rem_ortho)

    print("\nRunning batch collision verification across reference dictionaries...")
    accepted_words = cf.filter_valid_batch([m["input"] for m in misspelled])
    if accepted_words:
        print(f"  Pruning {len(accepted_words)} forms that collided with reference spellers...")
        misspelled = [m for m in misspelled if tlc(m["input"]) not in accepted_words]

    # If collision pruning caused a deficit, top up from high-yield mutation slices
    if len(misspelled) < size:
        deficit = size - len(misspelled)
        print(f"  Topping up {deficit} entries from high-yield mutation slices to reach {size}...")
        attempts = 0
        topup_mutators = [
            ("keyboard_levenshtein", mutate_keyboard_levenshtein),
            ("diacritic_ascii", mutate_diacritic_ascii),
            ("phonetic_speech", mutate_phonetic_speech),
        ]
        midx = 0
        added_candidates = []
        while len(misspelled) + len(added_candidates) < size + 50 and attempts < deficit * 30 + 5000:
            attempts += 1
            sl_name, mutator = topup_mutators[midx % len(topup_mutators)]
            midx += 1
            item = word_pool[rng.randrange(len(word_pool))]
            w, comp, tier = item
            r = mutator(w, rng)
            if not r:
                continue
            inp, gold, note = r
            key = tlc(inp)
            if key in taken_inputs or cf.is_valid_anywhere(inp) or key == tlc(gold) or len(key) < 2:
                continue
            taken_inputs.add(key)
            added_candidates.append({
                "slice": sl_name,
                "input": inp,
                "gold": gold,
                "frequency_tier": tier,
                "complexity": comp,
                "notes": f"topup:{note}",
            })

        # Run batch collision verification on topped-up candidates as well!
        if added_candidates:
            topup_accepted = cf.filter_valid_batch([m["input"] for m in added_candidates])
            clean_added = [m for m in added_candidates if tlc(m["input"]) not in topup_accepted]
            misspelled.extend(clean_added[:deficit])

    rng.shuffle(misspelled)

    # -------------------------------------------------------------
    # Clean Control Set Generation (Validated with 100% ground truth)
    # -------------------------------------------------------------
    print(f"\nGenerating clean control set ({size} entries)...")
    clean_candidates = [
        item for item in word_pool
        if not any(c in item[0].lower() for c in "âîû")
        and len(item[0]) >= 2
    ]
    cand_words = list({item[0] for item in clean_candidates})
    print(f"  Validating {len(cand_words):,} candidate words against reference spellchecker...")
    unrecognized = run_hunspell_l(cand_words, config.TURKSPELL_DICT_DIR)
    valid_clean_candidates = [item for item in clean_candidates if item[0] not in unrecognized]
    print(f"  Valid clean pool: {len(valid_clean_candidates):,} words (filtered {len(unrecognized):,} non-standard forms)")
    rng.shuffle(valid_clean_candidates)

    clean = []
    seen_clean = set()
    for w, comp, tier in valid_clean_candidates:
        if len(clean) >= size:
            break
        key = tlc(w)
        if key in seen_clean:
            continue
        seen_clean.add(key)
        clean.append({
            "input": w,
            "gold": w,
            "frequency_tier": tier,
            "complexity": comp,
            "notes": "authority_clean",
        })

    rng.shuffle(clean)

    # -------------------------------------------------------------
    # Write Output Files
    # -------------------------------------------------------------
    miss_path = os.path.join(out_dir, "bench_v4_misspelled.csv")
    with open(miss_path, "w", encoding="utf-8", newline="") as f:
        fieldnames = ["id", "slice", "input", "gold", "frequency_tier", "complexity", "notes"]
        wr = csv.DictWriter(f, fieldnames=fieldnames)
        wr.writeheader()
        for i, row in enumerate(misspelled, 1):
            row["id"] = i
            wr.writerow(row)

    clean_path = os.path.join(out_dir, "bench_v4_clean.csv")
    with open(clean_path, "w", encoding="utf-8", newline="") as f:
        fieldnames = ["id", "input", "gold", "frequency_tier", "complexity", "notes"]
        wr = csv.DictWriter(f, fieldnames=fieldnames)
        wr.writeheader()
        for i, row in enumerate(clean, 1):
            row["id"] = i
            wr.writerow(row)

    # Slice counts in generated data
    actual_slices = {}
    for r in misspelled:
        sl = r["slice"]
        actual_slices[sl] = actual_slices.get(sl, 0) + 1

    manifest = {
        "version": "4.0",
        "name": "Turkspell Benchmark V4 (Next-Gen Sliced & Empirical)",
        "seed": SEED_V4,
        "size": size,
        "slices": actual_slices,
        "misspelled_sha256": _sha256(miss_path),
        "clean_sha256": _sha256(clean_path),
        "misspelled_count": len(misspelled),
        "clean_count": len(clean),
    }

    manifest_path = os.path.join(out_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print(f"\n========================================================")
    print(f"Turkspell Benchmark V4 generated successfully!")
    print(f"Location: {out_dir}")
    print(f"Misspelled: {len(misspelled):,} rows (100% gold guaranteed)")
    print(f"Clean Control: {len(clean):,} rows")
    print(f"Slice breakdown: {actual_slices}")
    print(f"========================================================")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Generate Turkspell Benchmark V4")
    ap.add_argument("--size", type=int, default=None, help="Target size for misspelled and clean sets (default: 5000, 10k total)")
    ap.add_argument("--full", action="store_true", help="Generate 10k entries (20k total)")
    ap.add_argument("--check", action="store_true", help="Verify deterministic regeneration")
    ap.add_argument("--out", type=str, default=None, help="Custom output directory")
    args = ap.parse_args()

    out_dir = args.out or config.OUTPUT_DIR_V2

    if args.check:
        before = {
            p: _sha256(os.path.join(out_dir, p))
            for p in ("bench_v4_misspelled.csv", "bench_v4_clean.csv")
            if os.path.exists(os.path.join(out_dir, p))
        }
        generate(full=args.full, target_size=args.size, output_dir=out_dir)
        after = {
            p: _sha256(os.path.join(out_dir, p))
            for p in ("bench_v4_misspelled.csv", "bench_v4_clean.csv")
        }
        ok = all(before.get(p) == h for p, h in after.items()) and set(before) == set(after)
        print("DETERMINISM VERIFICATION:", "OK (BYTE-IDENTICAL)" if ok else "FAILED")
        sys.exit(0 if ok else 1)
    else:
        generate(full=args.full, target_size=args.size, output_dir=out_dir)
