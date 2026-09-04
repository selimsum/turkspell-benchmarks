#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Backward-compatible wrapper for run_complete_benchmark.py.

Redirects to the unified benchmark suite (run.py).
"""
import sys
from pathlib import Path

# Add repo root to sys.path
BASE_DIR = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(BASE_DIR))

from benchmark.cli import run_cli

if __name__ == "__main__":
    print("=" * 80)
    print("Note: benchmarks/run_complete_benchmark.py has been upgraded.")
    print("Now powered by the unified benchmark runner: python run.py")
    print("=" * 80)
    
    # If no arguments were given, default to running all suites
    if len(sys.argv) == 1:
        sys.argv.extend(["--suite", "all"])
        
    run_cli()
