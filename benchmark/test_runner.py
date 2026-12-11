# -*- coding: utf-8 -*-
"""Unit tests for benchmark/runner.py."""
import unittest
from unittest.mock import patch
import subprocess

from benchmark.runner import (
    _resolve_dict_base,
    parse_hunspell_a_output,
    run_hunspell_a_chunk,
    run_hunspell_a_parallel,
    run_hunspell_l,
)


class TestRunnerParser(unittest.TestCase):
    def test_parse_hunspell_a_mixed(self):
        """Ensure accepted words, words with suggestions, and words without suggestions parse correctly."""
        words = ["ktap", "ev", "xyzqwk"]
        stdout = """@(#) International Ispell Version 3.2.06 (but really Hunspell 1.7.0)
& ktap 2 0: kap, kitap

*

# xyzqwk 0

"""
        parsed = parse_hunspell_a_output(stdout, words)
        self.assertEqual(parsed["ktap"], ["kap", "kitap"])
        self.assertEqual(parsed["ev"], [])
        self.assertEqual(parsed["xyzqwk"], [])

    def test_parse_no_leak_between_adjacent_accepted_words(self):
        """Ensure accepted words do not overwrite prior words' suggestions."""
        words = ["misspelled1", "accepted1", "accepted2", "misspelled2"]
        stdout = """@(#) Banner
& misspelled1 1 0: fix1

*

*

& misspelled2 1 0: fix2

"""
        parsed = parse_hunspell_a_output(stdout, words)
        self.assertEqual(parsed["misspelled1"], ["fix1"])
        self.assertEqual(parsed["accepted1"], [])
        self.assertEqual(parsed["accepted2"], [])
        self.assertEqual(parsed["misspelled2"], ["fix2"])

    def test_empty_words(self):
        self.assertEqual(run_hunspell_a_chunk([], "dummy"), {})
        self.assertEqual(run_hunspell_a_parallel([], "dummy"), {})
        self.assertEqual(run_hunspell_l([], "dummy"), set())

    @patch("benchmark.runner.subprocess.run")
    def test_timeout_fallback(self, mock_run):
        # Simulate TimeoutExpired on a small batch
        mock_run.side_effect = subprocess.TimeoutExpired(cmd=["hunspell"], timeout=180)
        res = run_hunspell_a_chunk(["slow_word1", "slow_word2"], "dummy", timeout=180)
        # Should gracefully return empty suggestions instead of crashing
        self.assertEqual(res, {"slow_word1": [], "slow_word2": []})

    def test_resolve_dict_base(self):
        # Non-directory string remains standardized with forward slashes
        resolved = _resolve_dict_base("path/to/my_dict")
        self.assertEqual(resolved, "path/to/my_dict")

    @patch("benchmark.runner.find_hunspell_bin", return_value=None)
    def test_missing_hunspell_raises_helpful_error(self, _mock_find):
        with self.assertRaises(RuntimeError) as ctx:
            run_hunspell_l(["kitap"], "dummy")
        msg = str(ctx.exception)
        self.assertIn("HUNSPELL_BIN", msg)
        self.assertIn("apt-get install hunspell", msg)


if __name__ == "__main__":
    unittest.main()
