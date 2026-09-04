#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Turkspell Benchmarks Runner Entrypoint."""
import sys
from pathlib import Path

# Add repo root to sys.path
sys.path.insert(0, str(Path(__file__).parent.resolve()))

from benchmark.cli import run_cli

if __name__ == "__main__":
    run_cli()
