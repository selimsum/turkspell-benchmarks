# -*- coding: utf-8 -*-
"""Unit tests for benchmark suites and dataset loaders."""
import tempfile
from pathlib import Path
import pytest

from benchmark.config import DATASETS
from benchmark.suites import SUITES, get_suite, list_suites
from benchmark.suites.base import load_csv_pairs
from benchmark.suites.corpus_coverage import clean_token, get_dict_file_size_mb
from benchmark.suites.circumflex import CircumflexSuite
from benchmark.suites.gold_v4 import GoldV4Suite
from benchmark.suites.mukayese import MukayeseSuite
from benchmark.suites.deep_affix import DeepAffixSuite
from benchmark.suites.proper_nouns import ProperNounsSuite
from benchmark.suites.abbreviations import AbbreviationsSuite
from benchmark.suites.corpus_coverage import CorpusCoverageSuite


def test_list_and_get_suites():
    all_suites = list_suites()
    assert len(all_suites) >= 6
    keys = {s["key"] for s in all_suites}
    assert "v2" in keys
    assert "circumflex" in keys
    assert "mukayese" in keys
    assert "gold" in keys
    assert "corpus" in keys
    assert "deep_affix" in keys

    suite = get_suite("circumflex")
    assert isinstance(suite, CircumflexSuite)
    assert suite.name == "circumflex"

    with pytest.raises(KeyError):
        get_suite("non_existent_suite_name")


def test_load_csv_pairs_with_and_without_header():
    with tempfile.TemporaryDirectory() as tmpdir:
        # File with header
        f1 = Path(tmpdir) / "with_header.csv"
        f1.write_text("input,gold\nktap,kitap\nev,ev\n", encoding="utf-8")
        rows1 = load_csv_pairs(f1)
        assert len(rows1) == 2
        assert rows1[0]["input"] == "ktap"
        assert rows1[0]["gold"] == "kitap"

        # File without header
        f2 = Path(tmpdir) / "no_header.csv"
        f2.write_text("elma,elma\narmut,armud\n", encoding="utf-8")
        rows2 = load_csv_pairs(f2)
        assert len(rows2) == 2
        assert rows2[0]["gold"] == "elma"
        assert rows2[1]["gold"] == "armut"

        # Limit
        rows_limited = load_csv_pairs(f1, limit=1)
        assert len(rows_limited) == 1

        # FileNotFoundError
        with pytest.raises(FileNotFoundError):
            load_csv_pairs(Path(tmpdir) / "does_not_exist.csv")


def test_clean_token():
    assert clean_token("kitap,") == "kitap"
    assert clean_token('"Türkiye"') == "Türkiye"
    assert clean_token("12345") is None
    assert clean_token("...") is None
    assert clean_token("İstanbul!") == "İstanbul"


def test_circumflex_subsets():
    suite = CircumflexSuite()
    subsets = suite.get_subsets(limit=10)
    assert "Circumflex (TDK Standard)" in subsets
    assert "Circumflex (Dil Derneği Standard)" in subsets
    assert len(subsets["Circumflex (TDK Standard)"]) == 10
    assert len(subsets["Circumflex (Dil Derneği Standard)"]) == 10


def test_mukayese_subsets():
    suite = MukayeseSuite()
    subsets = suite.get_subsets(limit=10)
    assert "Mukayese V1 (Clean)" in subsets
    assert "Mukayese V2 (Clean)" in subsets
    assert len(subsets["Mukayese V1 (Clean)"]) == 10
    assert len(subsets["Mukayese V2 (Clean)"]) == 10


def test_gold_v4_subsets():
    suite = GoldV4Suite()
    subsets = suite.get_subsets(limit=10)
    assert "Gold V4 (TDK-only)" in subsets
    assert "Gold V4 (TDK + Dil Derneği)" in subsets
    assert len(subsets["Gold V4 (TDK-only)"]) == 10


def test_deep_affix_subsets():
    suite = DeepAffixSuite()
    subsets = suite.get_subsets(limit=10)
    assert "Deep Affixation Stress Test" in subsets
    sub = subsets["Deep Affixation Stress Test"]
    assert len(sub) == 10
    # Verify both clean and misspelled rows are sampled when limit is applied
    assert any(r["input"] == r["gold"] for r in sub)
    assert any(r["input"] != r["gold"] for r in sub)


def test_load_csv_pairs_filters_empty_gold_and_interleaves():
    with tempfile.TemporaryDirectory() as tmpdir:
        f = Path(tmpdir) / "mixed.csv"
        f.write_text(
            "input,gold,category\n"
            "junk1,,oov\n"
            "ktap,kitap,cat_a\n"
            "klm,kalem,cat_a\n"
            "dftr,defter,cat_b\n"
            "ev,ev,clean\n"
            "su,su,clean\n",
            encoding="utf-8",
        )
        all_rows = load_csv_pairs(f)
        # junk1 with empty gold must be filtered out
        assert len(all_rows) == 5
        assert all(r["gold"] and r["input"] for r in all_rows)

        # Limited sample must contain both clean and misspelled, and both categories
        lim_rows = load_csv_pairs(f, limit=4)
        assert len(lim_rows) == 4
        assert sum(1 for r in lim_rows if r["input"] == r["gold"]) == 2
        assert sum(1 for r in lim_rows if r["input"] != r["gold"]) == 2
        miss_cats = {r["category"] for r in lim_rows if r["input"] != r["gold"]}
        assert miss_cats == {"cat_a", "cat_b"}


def test_proper_nouns_suite():
    suite = ProperNounsSuite()
    assert suite.name == "proper_nouns"
    subsets = suite.get_subsets(limit=20)
    assert "Proper Nouns & Apostrophe (Combined)" in subsets
    assert "Missing Apostrophe Errors" in subsets
    assert "False Apostrophe Traps (TDK Rules)" in subsets
    assert "Lowercase Named Entity Traps" in subsets
    assert "Consonant Voicing Orthography" in subsets

    comb = subsets["Proper Nouns & Apostrophe (Combined)"]
    assert len(comb) == 20
    # Combined must contain both clean controls and misspelled test rows
    assert any(r["input"] == r["gold"] for r in comb)
    assert any(r["input"] != r["gold"] for r in comb)
    # Missing apostrophe errors slice verification
    miss_sub = subsets["Missing Apostrophe Errors"]
    assert any("'" in r["gold"] and "'" not in r["input"] for r in miss_sub if r["category"] == "misspelled")


def test_abbreviations_suite():
    suite = AbbreviationsSuite()
    assert suite.name == "abbreviations"
    subsets = suite.get_subsets(limit=20)
    assert "Abbreviations & Boundaries (Combined)" in subsets
    assert "Dotted Abbreviations (vb., Dr., Prof.)" in subsets
    assert "Acronym Punctuation (TBMM vs T.B.M.M.)" in subsets
    assert "Abbreviation Suffix Traps (yy.da vs yy.'da)" in subsets
    assert "Sentence Boundary Casing Controls" in subsets

    comb = subsets["Abbreviations & Boundaries (Combined)"]
    assert len(comb) == 20


def test_multi_domain_corpus_suite():
    suite = CorpusCoverageSuite()
    assert suite.name == "corpus"
    corpora = suite.get_corpora()
    assert "wiki" in corpora

    # Test token loading from bundled Wikipedia corpus
    wiki_tokens = suite.load_tokens("wiki", limit=200)
    assert len(wiki_tokens) > 0
    assert sum(wiki_tokens.values()) > 0

    # Optional local corpora are tested only if present
    for opt_key in ("magazine", "news"):
        if opt_key in corpora:
            opt_tokens = suite.load_tokens(opt_key, limit=200)
            assert len(opt_tokens) > 0
            assert sum(opt_tokens.values()) > 0
        else:
            with pytest.raises(FileNotFoundError, match="copyright"):
                suite.run({"dummy": "dummy"}, selected_corpus=opt_key)


def test_proper_nouns_dataset_harmony_and_orthography():
    rows = load_csv_pairs(DATASETS["proper_nouns"])
    assert len(rows) > 0

    # 1. No stray Unicode combining dot above (\u0307) from non-Turkish lowercasing
    assert not any("\u0307" in r["input"] or "\u0307" in r["gold"] for r in rows)

    clean_inputs = {r["input"] for r in rows if r.get("category") == "clean"}

    # 2. Broken forms must NOT appear as clean controls
    broken_clean_forms = {
        "Atatürk'i", "Atatürk'in",
        "Barış'da", "Barış'dan",
        "Elif'de", "Elif'den",
        "Fatih'de", "Fatih'den",
        "Kahramanmaraş'da", "Kahramanmaraş'dan",
        "Sivas'da", "Sivas'dan",
        "Melis'de", "Melis'den",
        "İstanbul'ı", "İstanbul'ın",
        "İnönü'nin", "İnönü'yi",
        "Öztürk'i", "Öztürk'in",
        "Karabük'i", "Karabük'in",
        "Gül'i", "Gül'in",
        "Koç'ı", "Koç'ın",
        "Kurt'ı", "Kurt'ın",
        "Oğuz'ı", "Oğuz'ın",
        "Sinop'ı", "Sinop'ın",
        "Trabzon'ı", "Trabzon'ın",
        "Yıldırım'e", "Yıldırım'de",
        "Kemal'da", "Kemal'la",
        "Alonyalı",
        "DSİ'le", "DSİ'e",
        "TSE'le",
        "NATO'a", "NATO'u", "NATO'la",
        "UNESCO'a", "UNESCO'u",
        "TDK'te", "TDK'e",
        "TRT'te",
        "YÖK'i",
        "RTÜK'i",
    }
    assert not (broken_clean_forms & clean_inputs)

    # 3. Corrected forms MUST appear as clean controls
    expected_clean_forms = {
        "Atatürk'ü", "Atatürk'ün",
        "Barış'ta",
        "Elif'te",
        "Fatih'te",
        "Kahramanmaraş'ta",
        "Sivas'ta",
        "Melis'te",
        "İstanbul'u", "İstanbul'un",
        "İnönü'nün", "İnönü'yü",
        "Öztürk'ü",
        "Karabük'ü",
        "Gül'ü",
        "Koç'u",
        "Kurt'u",
        "Oğuz'u",
        "Sinop'u",
        "Trabzon'u",
        "Yıldırım'da",
        "Kemal'de",
        "Alanyalı",
        "DSİ'yle", "DSİ'ye",
        "TSE'yle",
        "NATO'ya", "NATO'yu",
        "UNESCO'ya",
        "TDK'ye", "TDK'de",
        "TRT'de",
        "YÖK'ün",
        "RTÜK'ü",
    }
    assert expected_clean_forms <= clean_inputs

    # 4. Programmatic validation over ALL clean_person_inflected and clean_location_inflected rows
    vowels = set("aeıioöuü")
    front_vowels = set("eiöü")
    rounded_vowels = set("oöuü")
    hard_consonants = set("fstkçşhp")
    palatal_l_names = {"kemal"}

    inflected_rows = [
        r for r in rows
        if r.get("slice") in {"clean_person_inflected", "clean_location_inflected"}
    ]
    assert len(inflected_rows) > 0

    for row in inflected_rows:
        stem, suffix = row["input"].split("'", 1)
        low_stem = stem.replace("İ", "i").replace("I", "ı").lower()
        if low_stem in palatal_l_names:
            last_v = "e"
        else:
            last_v = next(ch for ch in reversed(low_stem) if ch in vowels)
        is_front = last_v in front_vowels
        is_rounded = last_v in rounded_vowels
        ends_vowel = low_stem[-1] in vowels
        hard_cons = low_stem[-1] in hard_consonants

        a_v = "e" if is_front else "a"
        i_v = ("ü" if is_rounded else "i") if is_front else ("u" if is_rounded else "ı")
        loc_c = "t" if hard_cons else "d"
        valid_suffixes = {
            f"{'y' if ends_vowel else ''}{a_v}",
            f"{loc_c}{a_v}",
            f"{loc_c}{a_v}n",
            f"{'y' if ends_vowel else ''}{i_v}",
            f"{'n' if ends_vowel else ''}{i_v}n",
            f"{'y' if ends_vowel else ''}l{a_v}",
        }
        assert suffix in valid_suffixes, f"Invalid inflection {row['input']!r} (expected one of {sorted(valid_suffixes)})"


def test_inflections_and_curated_fixes():
    from benchmark.inflections import inflect_noun

    nakil_forms = dict((form, desc) for form, desc in inflect_noun("nakil"))
    assert "naklimiz" in nakil_forms
    assert "nakilimiz" not in nakil_forms

    tuval_forms = dict((form, desc) for form, desc in inflect_noun("tuval"))
    assert "tuvalimiz" in tuval_forms
    assert "tuvalımız" not in tuval_forms

    circ_tdk = load_csv_pairs(DATASETS["circumflex_tdk"])
    circ_tdk_clean = {r["input"] for r in circ_tdk if r["input"] == r["gold"]}
    assert not ({"kâbe", "lâçin", "milâs", "hakkârili", "hakkârililik", "kâzımkarabekir", "celâlilik", "habeşî", "mağribî", "muhammedî"} & circ_tdk_clean)
    assert any(w[0].isupper() for w in circ_tdk_clean)

    gold_dd = load_csv_pairs(DATASETS["gold_v4_tdk_dd"])
    assert not any(r["input"] == "yarence" and r["gold"] == "yarence" for r in gold_dd)
    assert any(r["input"] == "yarence" and r["gold"] == "yârence" for r in gold_dd)



