# -*- coding: utf-8 -*-
"""Abbreviations and Sentence Boundary Dataset Compiler (trseg-41 & TDK Standard).

Compiles a specialized benchmark evaluating dotted abbreviations (vb., Dr., Prof.),
acronym punctuation rules (TBMM vs T.B.M.M.), abbreviation suffix rules (yy.da vs yy.'da),
and sentence-start capitalization boundary controls.
"""
import csv
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent.resolve()
ACTIVE_DATA_DIR = BASE_DIR / "data" / "active"
OUTPUT_PATH = ACTIVE_DATA_DIR / "abbreviations_segmentation.csv"

# 1. DOTTED ABBREVIATIONS (TDK Standard)
# (Correct with dot, common typo without dot, common casing error)
DOTTED_ABBREVS = [
    ("vb.", "vb", "VB."),
    ("vd.", "vd", "VD."),
    ("vs.", "vs", "VS."),
    ("yy.", "yy", "YY."),
    ("sf.", "sf", "SF."),
    ("s.", "s", "S."),
    ("bkz.", "bkz", "BKZ."),
    ("md.", "md", "MD."),
    ("çev.", "çev", "ÇEV."),
    ("fiz.", "fiz", "FİZ."),
    ("kim.", "kim", "KİM."),
    ("coğ.", "coğ", "COĞ."),
    ("dilb.", "dilb", "DİLB."),
    ("ed.", "ed", "ED."),
    ("anat.", "anat", "ANAT."),
    ("biy.", "biy", "BİY."),
    ("bot.", "bot", "BOT."),
    ("felse.", "felse", "FELSE."),
    ("geom.", "geom", "GEOM."),
    ("huk.", "huk", "HUK."),
    ("mim.", "mim", "MİM."),
    ("müz.", "müz", "MÜZ."),
    ("sos.", "sos", "SOS."),
    ("tar.", "tar", "TAR."),
    ("tel.", "tel", "TEL."),
    ("tiy.", "tiy", "TİY."),
    ("zool.", "zool", "ZOOL."),
    ("Alm.", "Alm", "alm."),
    ("İng.", "İng", "ing."),
    ("Fr.", "Fr", "fr."),
    ("İsp.", "İsp", "isp."),
    ("İtal.", "İtal", "ital."),
    ("Rus.", "Rus", "rus."),
    ("Arap.", "Arap", "arap."),
    ("Fars.", "Fars", "fars."),
    ("Yun.", "Yun", "yun."),
    ("Lat.", "Lat", "lat."),
    ("Dr.", "Dr", "dr."),
    ("Prof.", "Prof", "prof."),
    ("Doç.", "Doç", "doç."),
    ("Yrd. Doç.", "Yrd Doç", "yrd. doç."),
    ("Av.", "Av", "av."),
    ("Müh.", "Müh", "müh."),
    ("Mim.", "Mim", "mim."),
    ("Uzm.", "Uzm", "uzm."),
    ("Alb.", "Alb", "alb."),
    ("Yzb.", "Yzb", "yzb."),
    ("Bnb.", "Bnb", "bnb."),
    ("Tuğg.", "Tuğg", "tuğg."),
    ("Tümh.", "Tümh", "tümh."),
    ("Korg.", "Korg", "korg."),
    ("Org.", "Org", "org."),
    ("Gen.", "Gen", "gen."),
    ("Bşk.", "Bşk", "bşk."),
    ("Müd.", "Müd", "müd."),
    ("T.C.", "TC", "T.C"),
    ("T.", "T", "t."),
]

# 2. DOTTED ABBREVIATION SUFFIXES (TDK Rule: No Apostrophe, Attach Directly to Dot!)
# TDK: "Noktayla biten kısaltmalara ek getirildiğinde kesme işareti konmaz."
ABBREV_SUFFIX_PAIRS = [
    ("vb.leri", "vb.'leri", "vb'leri"),
    ("yy.da", "yy.'da", "yy'da"),
    ("yy.dan", "yy.'dan", "yy'dan"),
    ("yy.ın", "yy.'ın", "yy'ın"),
    ("sf.da", "sf.'da", "sf'da"),
    ("sf.dan", "sf.'dan", "sf'dan"),
    ("sf.ya", "sf.'ya", "sf'ya"),
    ("Alm.dan", "Alm.'dan", "Alm'dan"),
    ("İng.ye", "İng.'ye", "İng'ye"),
    ("İng.den", "İng.'den", "İng'den"),
    ("Fr.ca", "Fr.'ca", "Fr'ca"),
    ("Fr.dan", "Fr.'dan", "Fr'dan"),
    ("Rus.tan", "Rus.'tan", "Rus'tan"),
    ("Arap.tan", "Arap.'tan", "Arap'tan"),
    ("bkz.da", "bkz.'da", "bkz'da"),
    ("md.sinde", "md.'sinde", "md'sinde"),
    ("mad.ye", "mad.'ye", "mad'ye"),
    ("çev.in", "çev.'in", "çev'in"),
    ("Dr.un", "Dr.'un", "Dr'un"),
    ("Prof.un", "Prof.'un", "Prof'un"),
    ("Doç.un", "Doç.'un", "Doç'un"),
    ("Av.ın", "Av.'ın", "Av'ın"),
    ("Müh.e", "Müh.'e", "Müh'e"),
    ("Alb.a", "Alb.'a", "Alb'a"),
    ("Yzb.a", "Yzb.'a", "Yzb'a"),
]

# 3. ACRONYMS & PUNCTUATION (TDK Rule: No Dots Between Letters Except T.C. and T.)
ACRONYM_ITEMS = [
    ("TBMM", "T.B.M.M.", "tbmm"),
    ("TDK", "T.D.K.", "tdk"),
    ("TÜBİTAK", "T.Ü.B.İ.T.A.K.", "tübitak"),
    ("TRT", "T.R.T.", "trt"),
    ("MEB", "M.E.B.", "meb"),
    ("DSİ", "D.S.İ.", "dsi"),
    ("THY", "T.H.Y.", "thy"),
    ("AB", "A.B.", "ab"),
    ("ABD", "A.B.D.", "abd"),
    ("NATO", "N.A.T.O.", "nato"),
    ("UNESCO", "U.N.E.S.C.O.", "unesco"),
    ("ASELSAN", "A.S.E.L.S.A.N.", "aselsan"),
    ("AFAD", "A.F.A.D.", "afad"),
    ("RTÜK", "R.T.Ü.K.", "rtük"),
    ("YÖK", "Y.Ö.K.", "yök"),
    ("ÖSYM", "Ö.S.Y.M.", "ösym"),
    ("TSE", "T.S.E.", "tse"),
    ("KOSGEB", "K.O.S.G.E.B.", "kosgeb"),
    ("DPT", "D.P.T.", "dpt"),
    ("BM", "B.M.", "bm"),
    ("IMF", "I.M.F.", "imf"),
    ("OECD", "O.E.C.D.", "oecd"),
    ("SGK", "S.G.K.", "sgk"),
    ("MİT", "M.İ.T.", "mit"),
    ("BDDK", "B.D.D.K.", "bddk"),
    ("SPK", "S.P.K.", "spk"),
    ("TCDD", "T.C.D.D.", "tcdd"),
    ("BOTAŞ", "B.O.T.A.Ş.", "botaş"),
    ("TPAO", "T.P.A.O.", "tpao"),
    ("HAVELSAN", "H.A.V.E.L.S.A.N.", "havelsan"),
    ("ROKETSAN", "R.O.K.E.T.S.A.N.", "roketsan"),
]

# 4. SENTENCE BOUNDARY CASING (Words capitalized at sentence starts)
SENTENCE_START_WORDS = [
    "Ancak", "Ayrıca", "Bununla", "Bugün", "Çünkü", "Dolayısıyla",
    "Fakat", "Genellikle", "Halbuki", "İlk", "Kısaca", "Lakin",
    "Mademki", "Nitekim", "Oysa", "Öncelikle", "Sonuçta", "Şüphesiz",
    "Temel", "Uygulamada", "Üstelik", "Yalnızca", "Zaten",
    "Ev", "Okul", "Kitap", "Geldik", "Gördük", "Biliyoruz",
    "Yapılan", "Geliştirilen", "Sistem", "Model", "Veri", "Araştırma",
    "Yöntem", "Türkiye", "İstanbul", "Ankara", "Tarih", "Ekonomi",
    "Bilim", "Felsefe", "Toplum", "İnsan", "Sanat", "Edebiyat",
    "Hukuk", "Devlet", "Millet", "Yönetim", "Kurum", "Eğitim",
    "Sağlık", "Çevre", "Dünya", "Yaşam", "Gelecek", "Düşünce"
]


def generate_abbreviations_dataset():
    rows = []

    # 1. CLEAN DOTTED ABBREVIATIONS
    for correct, _, _ in DOTTED_ABBREVS:
        rows.append({
            "gold": correct,
            "input": correct,
            "slice": "clean_dotted_abbrev",
            "category": "clean",
            "rule_type": "TDK_DOTTED"
        })

    # 2. CLEAN ABBREVIATION INFLECTIONS (Directly attached to dot)
    for correct_inflected, _, _ in ABBREV_SUFFIX_PAIRS:
        rows.append({
            "gold": correct_inflected,
            "input": correct_inflected,
            "slice": "clean_abbrev_inflections",
            "category": "clean",
            "rule_type": "TDK_NO_APOSTROPHE_AFTER_DOT"
        })

    # 3. CLEAN ACRONYMS (No internal dots)
    for correct_acronym, _, _ in ACRONYM_ITEMS:
        rows.append({
            "gold": correct_acronym,
            "input": correct_acronym,
            "slice": "clean_acronyms",
            "category": "clean",
            "rule_type": "TDK_ACRONYM_NO_DOTS"
        })

    # 4. CLEAN SENTENCE START CAPITALIZATION CONTROLS
    for word in SENTENCE_START_WORDS:
        rows.append({
            "gold": word,
            "input": word,
            "slice": "clean_sentence_start_casing",
            "category": "clean",
            "rule_type": "SENTENCE_START_CAPITALIZATION"
        })

    # -------------------------------------------------------------
    # MISSPELLED TEST CASES
    # -------------------------------------------------------------

    # 5. MISSPELLED: MISSING DOT ON DOTTED ABBREVIATIONS
    for correct, no_dot, casing_err in DOTTED_ABBREVS:
        if no_dot != correct:
            rows.append({
                "gold": correct,
                "input": no_dot,
                "slice": "misspelled_missing_dot",
                "category": "misspelled",
                "rule_type": "MISSING_PERIOD"
            })
        if casing_err != correct:
            rows.append({
                "gold": correct,
                "input": casing_err,
                "slice": "misspelled_abbrev_casing",
                "category": "misspelled",
                "rule_type": "WRONG_CASING"
            })

    # 6. MISSPELLED: FALSE APOSTROPHE AFTER DOTTED ABBREVIATION
    for correct, false_apostrophe1, false_apostrophe2 in ABBREV_SUFFIX_PAIRS:
        rows.append({
            "gold": correct,
            "input": false_apostrophe1,
            "slice": "misspelled_abbrev_apostrophe_trap",
            "category": "misspelled",
            "rule_type": "FALSE_APOSTROPHE_AFTER_DOT"
        })
        if false_apostrophe2 != false_apostrophe1:
            rows.append({
                "gold": correct,
                "input": false_apostrophe2,
                "slice": "misspelled_abbrev_apostrophe_trap",
                "category": "misspelled",
                "rule_type": "FALSE_APOSTROPHE_NO_DOT"
            })

    # 7. MISSPELLED: FALSE INTERNAL DOTS IN ACRONYMS (T.B.M.M. vs TBMM)
    for correct, with_dots, lowercase_err in ACRONYM_ITEMS:
        rows.append({
            "gold": correct,
            "input": with_dots,
            "slice": "misspelled_acronym_internal_dots",
            "category": "misspelled",
            "rule_type": "FALSE_INTERNAL_DOTS"
        })
        rows.append({
            "gold": correct,
            "input": lowercase_err,
            "slice": "misspelled_acronym_casing",
            "category": "misspelled",
            "rule_type": "ACRONYM_LOWERCASE"
        })

    # 8. SENTENCE BOUNDARY MISMATCH (e.g. invalid middle-of-word periods or casing corruption)
    # Generate common sentence-boundary tokenization errors
    casing_corruptions = [
        ("Kitap", "kİtap"),
        ("Türkiye", "tÜrkiye"),
        ("İstanbul", "iStanbul"),
        ("Geldik", "gEldik"),
        ("Sistem", "sİstem"),
        ("Model", "mOdel"),
        ("Araştırma", "aRaştırma"),
        ("Yöntem", "yÖntem"),
        ("Bugün", "bUgün"),
        ("Sonuçta", "sOnuçta"),
    ]
    for gold, typo in casing_corruptions:
        rows.append({
            "gold": gold,
            "input": typo,
            "slice": "misspelled_sentence_boundary_casing",
            "category": "misspelled",
            "rule_type": "INVERTED_BOUNDARY_CASING"
        })

    # Deduplicate
    seen = set()
    deduped = []
    for r in rows:
        key = (r["gold"], r["input"])
        if key not in seen:
            seen.add(key)
            deduped.append(r)

    clean_count = sum(1 for r in deduped if r["gold"] == r["input"])
    miss_count = sum(1 for r in deduped if r["gold"] != r["input"])

    print(f"Compiled Abbreviations dataset: {len(deduped)} total rows ({clean_count} clean controls, {miss_count} misspelled pairs).")
    
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["gold", "input", "slice", "category", "rule_type"])
        writer.writeheader()
        writer.writerows(deduped)

    print(f"Saved dataset to {OUTPUT_PATH}")


if __name__ == "__main__":
    generate_abbreviations_dataset()
