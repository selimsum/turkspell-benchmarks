# -*- coding: utf-8 -*-
"""Turkspell-only benchmark: test the home dictionary and dump every failure
to a plain .txt report.

Checks, per dataset row:
  - clean set: words hunspell should ACCEPT -> failures are false positives
  - misspelled set: detection (should be flagged) + correction@1/@3 vs gold
    (space/case-normalized comparison so 'hersey -> her şey' counts)

Output: results/turkspell_failures_<date>.txt, human-readable sections.

Usage:
  python benchmark/run_turkspell_only.py                # full dataset
  python benchmark/run_turkspell_only.py --limit 100    # smoke
"""
import argparse
import csv
import os
import subprocess
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from benchmark import config

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def tlc(s: str) -> str:
    return s.replace("I", "ı").replace("İ", "i").lower()


def norm(s: str) -> str:
    return " ".join(tlc(s).split())


def dict_name() -> str:
    from benchmark.runner import _resolve_dict_base
    return _resolve_dict_base(str(config.TURKSPELL_DICT_DIR))


def hunspell_flags(words):
    p = subprocess.run(
        ["hunspell", "-d", dict_name(), "-l"],
        input="\n".join(w["input"] for w in words) + "\n",
        text=True, capture_output=True, encoding="utf-8", errors="replace",
    )
    if p.returncode != 0 and not p.stdout:
        raise RuntimeError(f"hunspell failed: {p.stderr[:200]}")
    return set(l.strip() for l in p.stdout.splitlines() if l.strip())


def hunspell_suggestions(words):
    """{word: [sugs]} from a single -a pass."""
    sug = {}
    for i in range(0, len(words), 2000):
        chunk = words[i:i + 2000]
        p = subprocess.run(
            ["hunspell", "-d", dict_name(), "-a"],
            input="\n".join(w["input"] for w in chunk) + "\n",
            text=True, capture_output=True, encoding="utf-8", errors="replace",
        )
        for line in p.stdout.splitlines():
            if line.startswith("&"):
                head, _, tail = line.partition(":")
                word = head.split()[1]
                sugs = [s.strip() for s in tail.split(",") if s.strip()]
                sug.setdefault(word, sugs)
            elif line.startswith("?"):
                sug.setdefault(line.split()[1], [])
    return sug


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()

    def load(filename, dataset_key):
        from benchmark.suites.base import _round_robin_by_group
        path = config.DATASETS.get(dataset_key)
        if not path or not path.exists():
            path = os.path.join(config.OUTPUT_DIR, filename)
        with open(path, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        return _round_robin_by_group(rows, args.limit) if args.limit else rows

    clean = load("bench_v2_clean.csv", "v2_clean")
    misspelled = load("bench_v2_misspelled_tdk.csv", "v2_misspelled_tdk")

    print(f"Turkspell-only run: {len(clean)} clean / {len(misspelled)} misspelled")
    flagged = hunspell_flags(clean + misspelled)
    to_suggest = [w for w in misspelled if w["input"] in flagged]
    print(f"Getting suggestions for {len(to_suggest)} flagged words...")
    sug = hunspell_suggestions(to_suggest)

    # --- classify ---
    fp_rows = [w for w in clean if w["input"] in flagged]

    det_missed = [w for w in misspelled if w["input"] not in flagged]
    corr1_bad, corr3_bad = [], []
    corr_n = 0; c1_ok = 0; c3_ok = 0
    for w in to_suggest:
        if not w["gold"]:
            continue                      # corpus_real has no gold
        corr_n += 1
        gold = norm(w["gold"])
        top = [norm(s) for s in sug.get(w["input"], [])[:3]]
        if top and top[0] == gold:
            c1_ok += 1
        else:
            corr1_bad.append((w, top))
        if gold in top:
            c3_ok += 1
        else:
            corr3_bad.append((w, top))

    precision = (len(clean) - len(fp_rows)) / len(clean) * 100
    recall = (len(misspelled) - len(det_missed)) / len(misspelled) * 100
    f1 = 2 * precision * recall / (precision + recall)
    c1 = c1_ok / corr_n * 100 if corr_n else None
    c3 = c3_ok / corr_n * 100 if corr_n else None

    # --- write report ---
    os.makedirs(config.RESULTS_DIR, exist_ok=True)
    date = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(config.RESULTS_DIR,
                            f"turkspell_failures_{date}.txt")
    L = []
    L.append("TURKSPELL BENCHMARK FAILURE REPORT")
    L.append(f"Generated : {datetime.now().isoformat(timespec='seconds')}")
    L.append(f"Dataset   : {config.OUTPUT_DIR}")
    L.append("")
    L.append("=== SUMMARY ===")
    L.append(f"Clean words          : {len(clean)}")
    L.append(f"Misspelled words     : {len(misspelled)}")
    L.append(f"Precision            : {precision:.2f}%  "
             f"(false positives: {len(fp_rows)})")
    L.append(f"Recall               : {recall:.2f}%  "
             f"(missed typos: {len(det_missed)})")
    L.append(f"F1                   : {f1:.2f}%")
    if corr_n:
        L.append(f"Correction@1         : {c1:.2f}%  ({c1_ok}/{corr_n})")
        L.append(f"Correction@3         : {c3:.2f}%  ({c3_ok}/{corr_n})")
    L.append("")

    L.append(f"=== FALSE POSITIVES — valid words flagged as errors "
             f"({len(fp_rows)}) ===")
    L.extend(w["input"] for w in fp_rows)
    L.append("")

    L.append(f"=== MISSED TYPOS — accepted but should be flagged "
             f"({len(det_missed)}) ===")
    for w in det_missed:
        gold = f" (gold: {w['gold']})" if w["gold"] else ""
        L.append(f"{w['input']}{gold}  [{w['slice']}]")
    L.append("")

    L.append(f"=== CORRECTION@1 MISSES — wrong first suggestion "
             f"({len(corr1_bad)}) ===")
    for w, top in corr1_bad:
        got = f" -> got: {', '.join(top[:3])}" if top else " -> no suggestions"
        L.append(f"{w['input']} (gold: {w['gold']}){got}  [{w['slice']}]")
    L.append("")

    L.append(f"=== NOT IN TOP-3 AT ALL ({len(corr3_bad)}) ===")
    for w, top in corr3_bad:
        L.append(f"{w['input']} (gold: {w['gold']})")

    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")

    print(L[-40] if len(L) > 40 else "\n".join(L))
    print(f"\nReport saved: {out_path}")


if __name__ == "__main__":
    main()
