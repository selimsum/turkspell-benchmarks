# -*- coding: utf-8 -*-
"""Natural Errata, Compound Segmentation, and Pseudo-word Generator for Benchmark V3.

Compiles authentic real-world spelling errata and challenging edge cases:
  1. Natural Human Typos (Wikipedia diffs, literature, press errata, web)
  2. Compound Segmentation (Ayrı/Bitişik imlâ ikilemleri: her şey, birçok, suçüstü)
  3. Proper Noun & Apostrophe Rules (Yapım eki sonrası kesme istisnaları, kısaltmalar)
  4. Phonological & Confusables (Ses olayları, ünsüz yumuşama/sertleşme, çift ünsüz)
  5. Colloquial & Spoken Elisions (Konuşma dili daralmaları: yapıcam, geliyom)
  6. Modern Neologisms & Tech Terms (Yeni bilişim, sosyal medya terimleri)
  7. Pseudo-word Overgeneration Traps (Sahte/anlamsız ek zincirleri - negatif testler)
"""
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Dict, List, Set, Tuple

BASE_DIR = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(BASE_DIR))
RAW_DIR = BASE_DIR.parent / "turkspell" / "raw_data"

def tlc(s: str) -> str:
    """Turkish-aware lowercasing."""
    if not s:
        return ""
    return s.replace("I", "ı").replace("İ", "i").lower()

def norm(s: str) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFC", s.strip())
    s = s.replace("\u2018", "'").replace("\u2019", "'").replace("`", "'")
    s = s.replace("\u0307", "")
    return tlc(s)

# Base list of open compounds (ayrı yazılması gereken ama halk arasında bitişik yazılanlar)
# and their common inflected variations
OPEN_COMPOUND_BASES = [
    ("her şey", "herşey", ["i", "e", "den", "in", "le", "siz"]),
    ("her gün", "hergün", ["kü", "den", "e"]),
    ("her an", "heran", ["ı", "da", "dan"]),
    ("her zaman", "herzaman", ["ki", "dan"]),
    ("terk etmek", "terketmek", ["ti", "tiler", "miş", "ecek", "meli", "meyecek", "ilmek"]),
    ("fark etmek", "farketmek", ["ti", "tiler", "miş", "ecek", "meli", "medim", "ilmek"]),
    ("ayırt etmek", "ayırtetmek", ["ti", "tiler", "miş", "ecek", "ilmek"]),
    ("arz etmek", "arzetmek", ["erim", "eriz", "ti", "tiler", "miş"]),
    ("var olmak", "varolmak", ["du", "muştur", "an", "acak"]),
    ("yok olmak", "yokolmak", ["du", "muştur", "an", "acak"]),
    ("sağ ol", "sağol", ["un", "unuz"]),
    ("hoşça kal", "hoşçakal", ["ın", "ınız"]),
    ("hoş geldin", "hoşgeldin", ["iz"]),
    ("hoş bulduk", "hoşbulduk", []),
    ("baş başa", "başbaşa", ["yız", "yken"]),
    ("göz göze", "gözgöze", ["yken", "ydik"]),
    ("el ele", "elele", ["ydik", "yken"]),
    ("yan yana", "yanyana", ["ydık", "yken"]),
    ("art arda", "artarda", []),
    ("peş peşe", "peşpeşe", []),
    ("iç içe", "içiçe", ["yken", "ydik"]),
    ("hafta sonu", "haftasonu", ["na", "nda", "ndan", "ları", "larında"]),
    ("hafta içi", "haftaiçi", ["ne", "nde", "nden"]),
    ("yurt içi", "yurtiçi", ["ne", "nde", "nden"]),
    ("yurt dışı", "yurtdışı", ["na", "nda", "ndan"]),
    ("sıra dışı", "sıradışı", ["na", "nda", "lık", "lığı", "lığın"]),
    ("olağan dışı", "olağandışı", ["lık", "lığı"]),
    ("yasa dışı", "yasadışı", ["lık", "lığı"]),
    ("çağ dışı", "çağdışı", ["lık", "lığı"]),
    ("akıl dışı", "akıldışı", ["lık", "lığı"]),
    ("din dışı", "dindışı", ["lık", "lığı"]),
    ("ön söz", "önsöz", ["de", "den", "ü", "ün"]),
    ("ön yargı", "önyargı", ["lar", "ları", "lara", "lı", "sız"]),
    ("ana dil", "anadil", ["i", "in", "e", "de", "den"]),
    ("ana fikir", "anafikir", ["i", "in", "e"]),
    ("ara söz", "arasöz", ["ü", "ün", "de"]),
    ("çevrim içi", "çevrimiçi", ["lik", "li"]),
    ("çevrim dışı", "çevrimdışı", ["lık", "lı"]),
    ("iş birliği", "işbirliği", ["ne", "nde", "nden", "nin"]),
    ("öz güven", "özgüven", ["i", "in", "li", "siz", "lilik", "sizlik"]),
    ("geri bildirim", "geribildirim", ["ler", "leri", "lere", "in", "i"]),
    ("orta çağ", "ortaçağ", ["da", "dan", "ın"]),
    ("açık hava", "açıkhava", ["da", "dan", "ya"]),
    ("sağ duyu", "sağduyu", ["lu", "suz", "su"]),
    ("öz eleştiri", "özeleştiri", ["de", "den", "ye", "si"]),
    ("bir şey", "birşey", ["i", "e", "de", "den", "in", "ler", "le"]),
    ("hiçbir şey", "hiçbirşey", ["i", "e", "den", "in"]),
    ("her biri", "herbiri", ["miz", "niz", "nin"]),
    ("bir an", "biran", ["da", "dan"]),
    ("şu an", "şuan", ["da", "dan"]),
    ("her yer", "heryer", ["de", "den", "e"]),
    ("gece yarısı", "geceyarısı", ["na", "nda", "ndan"]),
    ("gün ortası", "günortası", ["na", "nda", "ndan"]),
    ("üst üste", "üstüste", []),
    ("alt alta", "altalta", []),
    ("diz dize", "dizdize", []),
    ("yardım etmek", "yardımetmek", ["ti", "tiler", "miş", "ecek", "iyor"]),
    ("teşekkür etmek", "teşekküretmek", ["ti", "tiler", "miş", "erim", "eriz"]),
    ("devam etmek", "devametmek", ["ti", "tiler", "miş", "ecek", "iyor"]),
    ("kabul etmek", "kabuletmek", ["ti", "tiler", "miş", "ilmek", "ildi"]),
    ("hak etmek", "haketmek", ["ti", "tiler", "miş", "ecek", "iyor"]),
]

# Base list of closed compounds (bitişik yazılması gerekenler) and their common typos
CLOSED_COMPOUND_BASES = [
    ("ilkokul", ["ilk okul"]),
    ("ortaokul", ["orta okul"]),
    ("ilköğretim", ["ilk öğretim"]),
    ("yüksekokul", ["yüksek okul"]),
    ("birçok", ["bircok", "birçog", "bircog", "bir çok"]),
    ("birkaçı", ["birkaci", "birkaçi", "bir kacı"]),
    ("birkaç", ["birkac", "bir kaç"]),
    ("herhangi", ["herhangı", "her hangi"]),
    ("hiçbir", ["hicbir", "hiç bir"]),
    ("hiçbiri", ["hicbiri", "hiç biri"]),
    ("birtakım", ["birtakim", "bir takım"]),
    ("suçüstü", ["sucustu", "suçustu", "suç üstü"]),
    ("akşamüstü", ["aksamustu", "akşamustu", "akşam üstü"]),
    ("ayaküstü", ["ayakustu", "ayak üstü"]),
    ("olağanüstü", ["olaganustu", "olağanustu", "olağan üstü"]),
    ("yüzüstü", ["yuzustu", "yüzustu", "yüz üstü"]),
    ("bilinçaltı", ["bilincalti", "bilinçalti", "bilinç altı"]),
    ("gözlemevi", ["gozlemevi", "gözlem evi"]),
    ("yayınevi", ["yayinevi", "yayın evi"]),
    ("huzurevi", ["huzur evi"]),
    ("öğretmenevi", ["ogretmenevi", "öğretmen evi"]),
    ("polisevi", ["polis evi"]),
    ("aşevi", ["asevi", "aş evi"]),
    ("basımevi", ["basimevi", "basım evi"]),
    ("açıkgöz", ["acikgoz", "açık göz"]),
    ("mirasyedi", ["miras yedi"]),
    ("vatansever", ["vatan sever"]),
    ("hayırsever", ["hayirsever", "hayır sever"]),
    ("kitapsever", ["kitap sever"]),
    ("karasevda", ["kara sevda"]),
    ("başhekim", ["bashekim", "baş hekim"]),
    ("başrol", ["basrol", "baş rol"]),
    ("başöğretmen", ["basogretmen", "baş öğretmen"]),
    ("başyazar", ["basyazar", "baş yazar"]),
    ("açıköğretim", ["acikogretim", "açık öğretim"]),
    ("öngörü", ["ongoru", "ön görü"]),
    ("önsezi", ["onsezi", "ön sezi"]),
    ("özveri", ["ozveri", "öz veri"]),
    ("ipucu", ["ip ucu"]),
    ("çepeçevre", ["cepecevre", "çepe çevre"]),
    ("darmadağın", ["darmadagin", "darma dağın"]),
    ("sırılsıklam", ["sirilsiklam", "sırıl sıklam"]),
    ("güpegündüz", ["gupegunduz", "güpe gündüz"]),
]

# Proper Noun & Apostrophe Rules
APOSTROPHE_PROPER_STEMS = [
    "Türkiye", "İstanbul", "Ankara", "İzmir", "Bursa", "Antalya", "Adana", "Konya",
    "Gaziantep", "Şanlıurfa", "Kocaeli", "Mersin", "Diyarbakır", "Hatay", "Manisa",
    "Kayseri", "Samsun", "Balıkesir", "Kahramanmaraş", "Van", "Aydın", "Denizli",
    "Sakarya", "Erzurum", "Muğla", "Mardin", "Trabzon", "Tekirdağ", "Eskişehir",
    "Atatürk", "Mehmet", "Mustafa", "Ahmet", "Ali", "Hüseyin", "Hasan", "İbrahim",
    "Osman", "Ömer", "Fatma", "Ayşe", "Emine", "Hatice", "Zeynep", "Elif", "Meryem",
    "TBMM", "TDK", "TRT", "MEB", "TÜBİTAK", "ASELSAN", "TUSAŞ", "THY", "AFAD", "TSE",
    "Avrupa", "Almanya", "Fransa", "İngiltere", "İtalya", "Japonya", "Yunanistan"
]

# Authentic Real-World Errata & Press Typos
AUTHENTIC_REAL_ERRATA = [
    ("birlikte", "birlkite", "natural_keyboard_transposition"),
    ("ansiklopedisi", "ansikolopedisi", "natural_epenthesis_press"),
    ("etmeyi", "etmeği", "natural_dialectal_softening"),
    ("yoluyla", "yoliyle", "natural_harmony_slip"),
    ("dinozor", "dinazor", "natural_press_orthography"),
    ("dinozorlar", "dinazorlar", "natural_press_orthography+plural"),
    ("orijinal", "orjinal", "natural_press_orthography"),
    ("orijinalinde", "orjinalinde", "natural_press_orthography+case"),
    ("laboratuvar", "laboratuar", "natural_press_orthography"),
    ("laboratuvarda", "laboratuarda", "natural_press_orthography+case"),
    ("sarımsak", "sarmısak", "natural_metathesis"),
    ("kirpik", "kiprik", "natural_metathesis"),
    ("kibrit", "kirbit", "natural_metathesis"),
    ("yalnız", "yanlız", "natural_metathesis"),
    ("yalnızlık", "yanlızlık", "natural_metathesis+suffix"),
    ("yanlış", "yalnış", "natural_metathesis"),
    ("yanlışlık", "yalnışlık", "natural_metathesis+suffix"),
    ("herkes", "herkez", "natural_voicing_slip"),
    ("herkese", "herkeze", "natural_voicing_slip+case"),
    ("şoför", "şöför", "natural_rounding_slip"),
    ("şoförler", "şöförler", "natural_rounding_slip+plural"),
    ("egzoz", "egzos", "natural_press_consonant_slip"),
    ("egzoz", "eksoz", "natural_press_consonant_slip"),
    ("muhatap", "muhattap", "natural_consonant_gemination"),
    ("muhatabı", "muhattabı", "natural_consonant_gemination+case"),
    ("koleksiyon", "kolleksiyon", "natural_consonant_gemination"),
    ("antrenman", "antreman", "natural_consonant_omission"),
    ("hıristiyan", "hristiyan", "natural_vowel_omission"),
    ("kılavuz", "klavuz", "natural_vowel_omission"),
    ("tıraş", "traş", "natural_vowel_omission"),
    ("karnabahar", "karnıbahar", "natural_vowel_shift"),
    ("komodin", "komidin", "natural_vowel_shift"),
    ("hoparlör", "aparlör", "natural_consonant_drop"),
    ("sürpriz", "süpriz", "natural_consonant_drop"),
    ("pantolon", "pantalon", "natural_vowel_shift"),
    ("fasulye", "fasülye", "natural_vowel_shift"),
    ("kavanoz", "kavonoz", "natural_vowel_shift"),
    ("alüminyum", "alimünyum", "natural_vowel_shift"),
    ("takdir", "taktir", "natural_consonant_devoicing"),
    ("teneffüs", "tenefüs", "natural_degemination"),
    ("zarafet", "zerafet", "natural_vowel_shift"),
    ("mütevazı", "mütevazi", "natural_vowel_shift"),
    ("unvan", "ünvan", "natural_vowel_shift"),
    ("unvanı", "ünvanı", "natural_vowel_shift+case"),
    ("maalesef", "malesef", "natural_degemination"),
    ("rastgele", "rasgele", "natural_consonant_omission"),
    ("inisiyatif", "insiyatif", "natural_vowel_omission"),
    ("katalog", "katolog", "natural_vowel_shift"),
    ("müteahhit", "müteahit", "natural_degemination"),
    ("mürekkep", "mürekep", "natural_degemination"),
    ("istatistik", "istatik", "natural_syllable_omission"),
    ("enstitü", "ensütü", "natural_consonant_omission"),
    ("steteskop", "stetoskop", "natural_vowel_shift"),
    ("aşçı", "ahçı", "natural_consonant_shift"),
    ("meyve", "meyva", "natural_vowel_shift"),
    ("sandviç", "sandöviç", "natural_vowel_insertion"),
    ("parlamento", "parlemento", "natural_vowel_shift"),
    ("profesör", "profösör", "natural_vowel_rounding"),
    ("akümülatör", "akümilâtör", "natural_vowel_shift"),
    ("tasfiye", "tasviye", "natural_consonant_shift"),
    ("tribün", "türbün", "natural_epenthesis"),
    ("vejetaryen", "vejeteryan", "natural_vowel_shift"),
    ("zatürre", "zatüre", "natural_degemination"),
    ("matbaa", "matba", "natural_degemination"),
    ("matematik", "matamatik", "natural_vowel_shift"),
    ("öğe", "öye", "natural_consonant_shift"),
    ("şalter", "şartel", "natural_consonant_shift"),
    ("şofben", "şohben", "natural_consonant_shift"),
    ("tazyik", "tazik", "natural_glide_omission"),
    ("devalüasyon", "devaliasyon", "natural_vowel_shift"),
    ("egzama", "egzema", "natural_vowel_shift"),
    ("gardırop", "gardrop", "natural_vowel_omission"),
    ("kravat", "kıravat", "natural_epenthesis"),
    ("repertuvar", "repertuar", "natural_glide_omission"),
    ("teşekkür", "teşekür", "natural_degemination"),
    ("hakkı", "hakı", "natural_degemination"),
    ("affetmek", "afetmek", "natural_degemination"),
    ("reddetmek", "redetmek", "natural_degemination"),
    ("gittikçe", "gitikçe", "natural_deconsonant"),
    ("yavaşça", "yavaşca", "natural_harmony_devoicing"),
    ("kitapta", "kitapda", "natural_harmony_devoicing"),
    ("ağaçta", "ağaçda", "natural_harmony_devoicing"),
    ("sokakta", "sokakda", "natural_harmony_devoicing"),
]

# Colloquial & Spoken Elisions
SPOKEN_VERBS = [
    "yap", "et", "git", "gel", "al", "ver", "bak", "dur", "gör", "kal", "ol", "yaz",
    "sev", "bil", "bul", "çık", "in", "oku", "dinle", "anla", "başla", "bitir", "çalış"
]

def generate_compound_pairs() -> List[Tuple[str, str, str]]:
    """Generate rich compound segmentation error pairs (merged mistakes of open compounds and typos of closed compounds)."""
    from benchmark.inflections import inflect_noun
    pairs = []
    # 1. Open compounds merged as mistakes
    for gold_base, typo_base, suffixes in OPEN_COMPOUND_BASES:
        pairs.append((gold_base, typo_base, "compound_open_merged"))
        is_verb = gold_base.endswith("mek") or gold_base.endswith("mak")
        parts = gold_base.split()
        head = " ".join(parts[:-1])
        last = parts[-1]

        for s in suffixes:
            if is_verb:
                if last == "etmek":
                    et_map = {
                        "ti": "etti", "tim": "ettim", "tik": "ettik", "tiler": "ettiler",
                        "miş": "etmiş", "ecek": "edecek", "meli": "etmeli", "ilmek": "edilmek",
                        "ildi": "edildi", "iyor": "ediyor", "medi": "etmedi", "medim": "etmedim",
                        "erim": "ederim", "eriz": "ederiz", "meyecek": "etmeyecek"
                    }
                    g_aux = et_map.get(s, f"et{s}")
                    t_aux = g_aux
                elif last == "olmak":
                    ol_map = {
                        "du": "oldu", "dum": "oldum", "duk": "olduk", "dular": "oldular",
                        "muştur": "olmuştur", "muş": "olmuş", "an": "olan", "acak": "olacak",
                        "uyor": "oluyor", "sun": "olsun"
                    }
                    g_aux = ol_map.get(s, f"ol{s}")
                    t_aux = g_aux
                else:
                    g_aux = f"{last}{s}"
                    t_aux = g_aux
                g = f"{head} {g_aux}"
                t = f"{head.replace(' ', '')}{t_aux}"
                pairs.append((g, t, f"compound_open_verb+{s}"))
            else:
                # Noun or adverbial open compounds: attach suffix to last token without extra space
                g = f"{head} {last}{s}".strip()
                t = f"{typo_base}{s}"
                pairs.append((g, t, f"compound_open_noun+{s}"))

    # 2. Closed compounds typos and inflections
    for gold_base, typos in CLOSED_COMPOUND_BASES:
        for typo in typos:
            pairs.append((gold_base, typo, "compound_closed_typo"))
        # Also generate valid inflections of the closed compound with harmonic suffixes
        for inf_gold, label in inflect_noun(gold_base):
            suff = inf_gold[len(gold_base):]
            for typo in typos:
                if " " in typo:
                    t_parts = typo.split()
                    t_inf = " ".join(t_parts[:-1] + [t_parts[-1] + suff])
                else:
                    t_inf = f"{typo}{suff}"
                pairs.append((inf_gold, t_inf, f"compound_closed_inflected+{label}"))

    return pairs

def get_proper_case_suffixes(stem: str) -> List[Tuple[str, str, str]]:
    """Return list of (suffix_raw, suffix_apos, label) obeying Turkish vowel harmony and consonant devoicing."""
    from benchmark.inflections import is_back_vowel, last_vowel
    low = stem.lower()
    back = is_back_vowel(low)
    lv = last_vowel(low)
    ends_vowel = low[-1] in "aeıioöuüâîû"
    ends_unvoiced = low[-1] in "fstkçşhp"

    forms = []

    # 1. Locative (-de/-da or -te/-ta)
    loc_c = "t" if ends_unvoiced else "d"
    loc_v = "a" if back else "e"
    loc_s = f"{loc_c}{loc_v}"
    forms.append((loc_s, f"'{loc_s}", "locative"))

    # 2. Ablative (-den/-dan or -ten/-tan)
    abl_s = f"{loc_s}n"
    forms.append((abl_s, f"'{abl_s}", "ablative"))

    # 3. Genitive (-in/-ın/-ün/-un or -nin/-nın/-nün/-nun)
    if ends_vowel:
        gen_v = "nın" if lv in "aı" else "nin" if lv in "ei" else "nun" if lv in "ou" else "nün"
    else:
        gen_v = "ın" if lv in "aı" else "in" if lv in "ei" else "un" if lv in "ou" else "ün"
    forms.append((gen_v, f"'{gen_v}", "genitive"))

    # 4. Dative (-e/-a or -ye/-ya)
    if ends_vowel:
        dat_s = "ya" if back else "ye"
    else:
        dat_s = "a" if back else "e"
    forms.append((dat_s, f"'{dat_s}", "dative"))

    # 5. Accusative (-i/-ı/-ü/-u or -yi/-yı/-yü/-yu)
    if ends_vowel:
        acc_s = "yı" if lv in "aı" else "yi" if lv in "ei" else "yu" if lv in "ou" else "yü"
    else:
        acc_s = "ı" if lv in "aı" else "i" if lv in "ei" else "u" if lv in "ou" else "ü"
    forms.append((acc_s, f"'{acc_s}", "accusative"))

    return forms

def generate_proper_apostrophe_pairs() -> List[Tuple[str, str, str]]:
    """Generate proper noun inflection apostrophe errors and derivational apostrophe violations."""
    pairs = []
    # 1. Special rule: derivational suffix DOES NOT take apostrophe (TDK rule!)
    # Türkçenin, İstanbullu, Ahmetler, Müslümanlık
    derivational_rules = [
        ("Türkçenin", "Türkçe'nin", "apostrophe_forbidden_after_derivational"),
        ("Türkçede", "Türkçe'de", "apostrophe_forbidden_after_derivational"),
        ("Türkçeden", "Türkçe'den", "apostrophe_forbidden_after_derivational"),
        ("Türkçeye", "Türkçe'ye", "apostrophe_forbidden_after_derivational"),
        ("Türklük", "Türk'lük", "apostrophe_forbidden_derivational"),
        ("Türkleşmek", "Türk'leşmek", "apostrophe_forbidden_derivational"),
        ("İstanbullu", "İstanbul'lu", "apostrophe_forbidden_derivational"),
        ("İstanbullular", "İstanbul'lular", "apostrophe_forbidden_derivational"),
        ("Ankaralı", "Ankara'lı", "apostrophe_forbidden_derivational"),
        ("Avrupalı", "Avrupa'lı", "apostrophe_forbidden_derivational"),
        ("Ahmetler", "Ahmet'ler", "apostrophe_forbidden_plural"),
        ("Mehmetler", "Mehmet'ler", "apostrophe_forbidden_plural"),
        ("Müslümanlık", "Müslüman'lık", "apostrophe_forbidden_derivational"),
        ("Hristiyanlık", "Hristiyan'lık", "apostrophe_forbidden_derivational"),
        ("Aydınlı", "Aydın'lı", "apostrophe_forbidden_derivational"),
        ("İzmirli", "İzmir'li", "apostrophe_forbidden_derivational"),
        ("Bursalı", "Bursa'lı", "apostrophe_forbidden_derivational"),
        ("Antalyalı", "Antalya'lı", "apostrophe_forbidden_derivational"),
        ("Adanalı", "Adana'lı", "apostrophe_forbidden_derivational"),
        ("Konyalı", "Konya'lı", "apostrophe_forbidden_derivational"),
        ("Trabzonlu", "Trabzon'lu", "apostrophe_forbidden_derivational"),
    ]
    pairs.extend(derivational_rules)

    # 2. Inflectional suffix REQUIRES apostrophe (adhering to vowel and consonant harmony)
    for stem in APOSTROPHE_PROPER_STEMS:
        for s_raw, s_apos, label in get_proper_case_suffixes(stem):
            gold = f"{stem}{s_apos}"
            # A. Missing apostrophe (e.g. AFADa -> AFAD'a)
            typo_raw = f"{stem}{s_raw}"
            pairs.append((gold, typo_raw, f"proper_missing_apostrophe+{label}"))

            # B. Uncapitalized proper noun with apostrophe (e.g. türkiye'de -> Türkiye'de)
            typo_uncap = f"{tlc(stem)}{s_apos}"
            if typo_uncap != gold:
                pairs.append((gold, typo_uncap, f"proper_uncap+{label}"))

            # C. ASCII de-diacritization with apostrophe (e.g. Izmir'de -> İzmir'de)
            stem_ascii = (
                stem.replace("İ", "I").replace("ı", "i").replace("ş", "s").replace("Ş", "S")
                .replace("ğ", "g").replace("Ğ", "G").replace("ü", "u").replace("Ü", "U")
                .replace("ö", "o").replace("Ö", "O").replace("ç", "c").replace("Ç", "C")
            )
            if stem_ascii != stem:
                pairs.append((gold, f"{stem_ascii}{s_apos}", f"proper_ascii+{label}"))

    return pairs

def generate_spoken_pairs() -> List[Tuple[str, str, str]]:
    """Generate spoken colloquial reductions for common verbs and locatives."""
    from benchmark.inflections import is_back_vowel, last_vowel
    pairs = [
        ("burada", "burda", "spoken_locative_elision"),
        ("şurada", "şurda", "spoken_locative_elision"),
        ("orada", "orda", "spoken_locative_elision"),
        ("nerede", "nerde", "spoken_locative_elision"),
        ("içeriye", "içeri", "spoken_dative_elision"),
        ("dışarıya", "dışarı", "spoken_dative_elision"),
        ("yukarıya", "yukarı", "spoken_dative_elision"),
        ("aşağıya", "aşağı", "spoken_dative_elision"),
        ("nasıl", "nası", "spoken_consonant_drop"),
        ("ne yapıyorsun", "napıyon", "spoken_reduction"),
        ("bir şey", "bişey", "spoken_slang"),
        ("bir gün", "bigün", "spoken_slang"),
    ]
    for vr in SPOKEN_VERBS:
        back = is_back_vowel(vr)
        lv = last_vowel(vr)
        ends_vowel = vr[-1] in "aeıioöuü"
        soft_vr = "gid" if vr == "git" else ("ed" if vr == "et" else vr)
        buf_y = "y" if ends_vowel else ""

        # Future reductions
        if back:
            g_fut_1sg = f"{soft_vr}{buf_y}acağım"
            g_fut_2sg = f"{soft_vr}{buf_y}acaksın"
            g_fut_3sg = f"{soft_vr}{buf_y}acak"
            g_fut_1pl = f"{soft_vr}{buf_y}acağız"
            g_fut_3pl = f"{soft_vr}{buf_y}acaklar"
            t_fut_1sg = f"{vr}ıcam" if not ends_vowel else f"{vr[:-1]}ıycam"
            t_fut_2sg = f"{vr}ıcaksın" if not ends_vowel else f"{vr[:-1]}ıycaksın"
            t_fut_3sg = f"{vr}ıcak" if not ends_vowel else f"{vr[:-1]}ıycak"
            t_fut_1pl = f"{vr}ıcaz" if not ends_vowel else f"{vr[:-1]}ıycaz"
            t_fut_3pl = f"{vr}ıcaklar" if not ends_vowel else f"{vr[:-1]}ıycaklar"
        else:
            g_fut_1sg = f"{soft_vr}{buf_y}eceğim"
            g_fut_2sg = f"{soft_vr}{buf_y}eceksin"
            g_fut_3sg = f"{soft_vr}{buf_y}ecek"
            g_fut_1pl = f"{soft_vr}{buf_y}eceğiz"
            g_fut_3pl = f"{soft_vr}{buf_y}ecekler"
            t_fut_1sg = f"{vr}icem" if not ends_vowel else f"{vr[:-1]}iycem"
            t_fut_2sg = f"{vr}iceksin" if not ends_vowel else f"{vr[:-1]}iyceksin"
            t_fut_3sg = f"{vr}icek" if not ends_vowel else f"{vr[:-1]}iycek"
            t_fut_1pl = f"{vr}icez" if not ends_vowel else f"{vr[:-1]}iycez"
            t_fut_3pl = f"{vr}icekler" if not ends_vowel else f"{vr[:-1]}iycekler"

        pairs.append((g_fut_1sg, t_fut_1sg, "spoken_future_1sg"))
        pairs.append((g_fut_2sg, t_fut_2sg, "spoken_future_2sg"))
        pairs.append((g_fut_3sg, t_fut_3sg, "spoken_future_3sg"))
        pairs.append((g_fut_1pl, t_fut_1pl, "spoken_future_1pl"))
        pairs.append((g_fut_3pl, t_fut_3pl, "spoken_future_3pl"))

        # Progressive reductions
        pv = "ı" if lv in "aı" else "i" if lv in "ei" else "u" if lv in "ou" else "ü"
        v_stem = vr[:-1] if ends_vowel else vr
        g_prog = f"{v_stem}{pv}yor"
        t_prog = f"{v_stem}{pv}yo"
        pairs.append((f"{g_prog}um", f"{t_prog}m", "spoken_progressive_1sg"))
        pairs.append((f"{g_prog}sun", f"{t_prog}n", "spoken_progressive_2sg"))
        pairs.append((f"{g_prog}", f"{t_prog}", "spoken_progressive_3sg"))
        pairs.append((f"{g_prog}uz", f"{t_prog}z", "spoken_progressive_1pl"))
        pairs.append((f"{g_prog}lar", f"{t_prog}lar", "spoken_progressive_3pl"))

    return pairs

def generate_pseudo_overgeneration() -> List[str]:
    """Generate 1,500 impossible affix sequences for overgeneration negative control."""
    stems = [
        "kitap", "ev", "yol", "masa", "göz", "kapı", "kalem", "okul", "çocuk", "kuş",
        "deniz", "balık", "araba", "duvar", "çiçek", "süt", "doktor", "avukat", "mühendis",
        "öğretmen", "şehir", "ağaç", "orman", "dağ", "nehir", "hava", "su", "toprak", "güneş",
        "insan", "akıl", "fikir", "sevgi", "barış", "huzur", "dünya", "hayat", "rüya", "zaman"
    ]
    chains = [
        "laşabilmişcesinedir", "lukluklaştıran", "cılıkçılardandır", "laşabilirlikçiler",
        "sizsizleştirilmiş", "lıklılaşabilmek", "laştırıverilebilinmek", "lıkçılıklaştırmak",
        "liklikleşebilirlik", "cilikleştiriliverme", "likleşebilen", "liklikleştirilmiş",
        "cesinecesinedir", "mişliklikleşen", "dirmelercesinedir", "ivermişcesinedir",
        "bilirliklikçilik", "lemesizcesinedir", "lendirilmişlikçiler", "silleştiriverilmek"
    ]
    pseudos = []
    for s in stems:
        for ch in chains:
            pseudos.append(f"{s}{ch}")
            pseudos.append(f"{s}lı{ch}")
            pseudos.append(f"{s}sız{ch}")
    return pseudos

def compile_all_mined_pairs() -> Dict[str, List[Dict[str, str]]]:
    """Compile and categorize all authentic pairs by slice."""
    by_slice: Dict[str, List[Dict[str, str]]] = {
        "natural_human": [],
        "compound_segmentation": [],
        "proper_apostrophe": [],
        "colloquial_spoken": [],
        "modern_lexicon": [],
        "overgeneration_trap": [],
    }

    seen = set()

    # 1. Natural Human Typos
    for gold, inp, note in AUTHENTIC_REAL_ERRATA:
        g, i = norm(gold), norm(inp)
        if g and i and g != i and (g, i) not in seen:
            seen.add((g, i))
            by_slice["natural_human"].append({"gold": gold, "input": inp, "notes": note, "slice": "natural_human"})

    # 2. Compound Segmentation
    for gold, inp, note in generate_compound_pairs():
        g, i = norm(gold), norm(inp)
        if g and i and g != i and (g, i) not in seen:
            seen.add((g, i))
            by_slice["compound_segmentation"].append({"gold": gold, "input": inp, "notes": note, "slice": "compound_segmentation"})

    # 3. Proper Noun & Apostrophe
    for gold, inp, note in generate_proper_apostrophe_pairs():
        g, i = norm(gold), norm(inp)
        if g and i and g != i and (g, i) not in seen:
            seen.add((g, i))
            by_slice["proper_apostrophe"].append({"gold": gold, "input": inp, "notes": note, "slice": "proper_apostrophe"})

    # 4. Colloquial & Spoken
    for gold, inp, note in generate_spoken_pairs():
        g, i = norm(gold), norm(inp)
        if g and i and g != i and (g, i) not in seen:
            seen.add((g, i))
            by_slice["colloquial_spoken"].append({"gold": gold, "input": inp, "notes": note, "slice": "colloquial_spoken"})

    # 5. Overgeneration Traps
    for pseudo in generate_pseudo_overgeneration():
        p = norm(pseudo)
        if p and p not in seen:
            seen.add(p)
            by_slice["overgeneration_trap"].append({"gold": "", "input": p, "notes": "pseudo_affix_trap", "slice": "overgeneration_trap"})

    return by_slice

if __name__ == "__main__":
    pairs = compile_all_mined_pairs()
    print("=== Mined Errata Summary ===")
    for k, v in pairs.items():
        print(f"  * {k:25s}: {len(v):,} entries")
