# -*- coding: utf-8 -*-
"""Unit tests for Benchmark V4 mutations, inflections, and empirical miner."""
import random
import pytest

from benchmark.mutations import (
    mutate_keyboard_levenshtein,
    mutate_diacritic_ascii,
    mutate_phonetic_speech,
    mutate_morphophonological,
    mutate_circumflex,
    ORTHOGRAPHY_PAIRS,
    KEY_NEIGHBORS,
    DIACRITIC_FOLDS,
)
from benchmark.inflections import inflect_noun, inflect_verb, is_back_vowel
from benchmark.mine_empirical_pairs import get_empirical_pairs


def test_keyboard_neighbors_comprehensive():
    assert "a" in KEY_NEIGHBORS
    assert "ş" in KEY_NEIGHBORS
    assert "ğ" in KEY_NEIGHBORS
    assert len(KEY_NEIGHBORS) >= 28


def test_mutate_keyboard_levenshtein_operations():
    rng = random.Random(42)
    words = ["kitap", "geldi", "program", "çalışıyor", "evlerimizde", "telefon"]
    ops_seen = set()
    for w in words * 20:
        res = mutate_keyboard_levenshtein(w, rng)
        if res is not None:
            inp, gold, note = res
            assert gold == w
            assert inp != gold
            op = note.split(":")[0]
            ops_seen.add(op)
    # Should see substitution, omission, insertion, or transposition
    assert "key-sub" in ops_seen
    assert any("omit" in op for op in ops_seen)


def test_mutate_diacritic_ascii():
    rng = random.Random(123)
    res_single = mutate_diacritic_ascii("öğretmen", rng)
    assert res_single is not None
    inp, gold, note = res_single
    assert gold == "öğretmen"
    assert inp != gold
    assert any(c in "ogretmen" for c in inp)


def test_mutate_phonetic_speech_metathesis():
    rng = random.Random(999)
    # Test yalnız -> yanlız or similar
    res = mutate_phonetic_speech("yalnız", rng)
    assert res is not None
    inp, gold, note = res
    assert gold == "yalnız"
    assert "nl" in inp


def test_mutate_phonetic_speech_silent_gh():
    rng = random.Random(777)
    res = mutate_phonetic_speech("değil", rng)
    assert res is not None
    inp, gold, note = res
    assert gold == "değil"
    assert "ğ" not in inp


def test_mutate_morphophonological_harmony():
    rng = random.Random(555)
    res = mutate_morphophonological("kitaplar", rng)
    assert res is not None
    inp, gold, note = res
    assert gold == "kitaplar"
    assert inp == "kitapler"


def test_mutate_morphophonological_hardening():
    rng = random.Random(333)
    res = mutate_morphophonological("yurttan", rng)
    assert res is not None
    inp, gold, note = res
    assert gold == "yurttan"
    assert inp == "yurtdan"


def test_mutate_circumflex():
    rng = random.Random(888)
    res = mutate_circumflex("rüzgâr", rng)
    assert res is not None
    inp, gold, note = res
    assert gold == "rüzgâr"
    assert inp == "rüzgar"


def test_orthography_pairs_integrity():
    assert len(ORTHOGRAPHY_PAIRS) >= 30
    for gold, typo, note in ORTHOGRAPHY_PAIRS:
        assert gold != typo
        assert len(gold) > 0 and len(typo) > 0


def test_inflections_vowel_harmony():
    assert is_back_vowel("kitap") is True
    assert is_back_vowel("ev") is False
    assert is_back_vowel("gözlük") is False

    noun_forms = {label: form for form, label in inflect_noun("ev")}
    assert noun_forms["plural"] == "evler"
    assert noun_forms["locative"] == "evde"
    assert noun_forms["ablative"] == "evden"
    assert noun_forms["possessive_1pl"] == "evimiz"

    noun_forms_k = {label: form for form, label in inflect_noun("kitap")}
    assert noun_forms_k["plural"] == "kitaplar"
    assert noun_forms_k["locative"] == "kitapta"
    assert noun_forms_k["ablative"] == "kitaptan"
    assert noun_forms_k["possessive_1pl"] == "kitabımız"

    # Test 4-way vowel harmony for rounded vowels
    noun_forms_oyum = {label: form for form, label in inflect_noun("oyum")}
    assert noun_forms_oyum["possessive_1pl"] == "oyumumuz"

    # Test that loanwords ending in t do NOT soften to d
    noun_forms_imaret = {label: form for form, label in inflect_noun("imaret")}
    assert noun_forms_imaret["possessive_1pl"] == "imaretimiz"

    noun_forms_tadilat = {label: form for form, label in inflect_noun("tadilat")}
    assert noun_forms_tadilat["possessive_1pl"] == "tadilatımız"

    verb_forms = {label: form for form, label in inflect_verb("gel")}
    assert verb_forms["past_3sg"] == "geldi"
    assert verb_forms["future_3sg"] == "gelecek"
    assert verb_forms["prog_1pl"] == "geliyoruz"


def test_empirical_pairs_guarantees():
    pairs = get_empirical_pairs()
    assert len(pairs) >= 80
    for p in pairs:
        assert p["gold"], f"Missing gold for {p}"
        assert p["input"], f"Missing input for {p}"
        assert p["gold"].lower() != p["input"].lower()
        assert p["slice"] == "empirical_real"
