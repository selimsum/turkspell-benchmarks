# -*- coding: utf-8 -*-
"""Deterministic typo mutation engines for Turkspell Benchmark V4.

Six realistic typo axes:
  1. keyboard_levenshtein   - Adjacent-key substitution, omission, insertion, transposition (QWERTY & F)
  2. diacritic_ascii       - Partial & full ASCII-typing folds (ş->s, ğ->g, ı->i, ö->o, ü->u, ç->c, â->a, î->i, û->u)
  3. phonetic_speech       - Metathesis, silent-ğ deletion, colloquial spoken reductions (-ıcam, -ıyo, vb.)
  4. morphophonological    - Vowel harmony violations, consonant softening/hardening violations, vowel dropping
  5. orthography           - De/da, ki, mi compound spacing, common split/merge mistakes (her şey -> herşey)
  6. circumflex            - â, î, û removal and standard orthography shifts

All mutators are deterministic given a random.Random instance and return:
  (input, gold, note) or None
"""
import re

# --- 1. KEYBOARD LAYOUTS (Turkish QWERTY & F-Klavye) ---
_QWERTY_ROWS = [
    "qwertyuıopğü",
    "asdfghjklşi",
    "zxcvbnmöç",
]

_F_ROWS = [
    "fgğıodrnhpqw",
    "uıeaıtkmlyş",
    "jözvçbcyz",
]

def _build_neighbors(rows):
    nbrs = {}
    for row in rows:
        for i, ch in enumerate(row):
            nbrs.setdefault(ch, [])
            if i > 0 and row[i - 1] not in nbrs[ch]:
                nbrs[ch].append(row[i - 1])
            if i < len(row) - 1 and row[i + 1] not in nbrs[ch]:
                nbrs[ch].append(row[i + 1])
    for ri in range(len(rows) - 1):
        upper, lower = rows[ri], rows[ri + 1]
        for i, ch in enumerate(upper):
            for j in (i - 1, i, i + 1):
                if 0 <= j < len(lower):
                    tgt = lower[j]
                    nbrs.setdefault(ch, [])
                    if tgt not in nbrs[ch]:
                        nbrs[ch].append(tgt)
                    nbrs.setdefault(tgt, [])
                    if ch not in nbrs[tgt]:
                        nbrs[tgt].append(ch)
    return nbrs

KEY_NEIGHBORS_QWERTY = _build_neighbors(_QWERTY_ROWS)
KEY_NEIGHBORS_F = _build_neighbors(_F_ROWS)

# Merged keyboard neighbors with QWERTY preference
KEY_NEIGHBORS = {}
for _k in set(KEY_NEIGHBORS_QWERTY) | set(KEY_NEIGHBORS_F):
    q_list = KEY_NEIGHBORS_QWERTY.get(_k, [])
    f_list = [c for c in KEY_NEIGHBORS_F.get(_k, []) if c not in q_list]
    KEY_NEIGHBORS[_k] = q_list + f_list

# --- 2. ASCII & DIACRITIC FOLDS ---
DIACRITIC_FOLDS = {
    "ş": "s", "ğ": "g", "ç": "c", "ö": "o", "ü": "u", "ı": "i",
    "â": "a", "î": "i", "û": "u",
    "Ş": "S", "Ğ": "G", "Ç": "C", "Ö": "O", "Ü": "U", "İ": "I",
    "Â": "A", "Î": "I", "Û": "U",
}

# --- 3. PHONETIC & SPEECH PATTERNS ---
_PHONETIC_PATTERNS = [
    # Metathesis: ln <-> nl (yalnız <-> yanlız)
    (re.compile(r"ln", re.IGNORECASE), "nl", "metathesis-ln"),
    (re.compile(r"nl", re.IGNORECASE), "ln", "metathesis-nl"),
    # Metathesis: rp <-> pr (kirpik <-> kiprik)
    (re.compile(r"rp", re.IGNORECASE), "pr", "metathesis-rp"),
    (re.compile(r"pr", re.IGNORECASE), "rp", "metathesis-pr"),
    # Metathesis: br <-> rb (kibrit <-> kirbit)
    (re.compile(r"br", re.IGNORECASE), "rb", "metathesis-br"),
    # Metathesis: kş <-> şk (ekşi <-> eşki)
    (re.compile(r"kş", re.IGNORECASE), "şk", "metathesis-kş"),
    # Metathesis / Substitution: sk <-> kz / rkez <-> rkes (herkes <-> herkez)
    (re.compile(r"rkes$", re.IGNORECASE), "rkez", "phonetic-herkez"),
    # Şefkat -> şevkat
    (re.compile(r"fkat", re.IGNORECASE), "vkat", "phonetic-fkat"),
    # Silent-ğ deletion between vowels or vowel+consonant
    (re.compile(r"([aeıioöuü])ğ([aeıioöuü])", re.IGNORECASE), r"\1\2", "silent-gh-drop"),
    (re.compile(r"([aeıioöuü])ğ([lrmn])", re.IGNORECASE), r"\1\2", "silent-gh-cons-drop"),
    # Future tense colloquial reduction (-acağım -> -ıcam, -eceğim -> -icem, -cak, -cek)
    (re.compile(r"acağım$", re.IGNORECASE), "ıcam", "future-spoken-elision"),
    (re.compile(r"eceğim$", re.IGNORECASE), "icem", "future-spoken-elision"),
    (re.compile(r"acağız$", re.IGNORECASE), "ıcaz", "future-spoken-elision"),
    (re.compile(r"eceğiz$", re.IGNORECASE), "icez", "future-spoken-elision"),
    (re.compile(r"acak$", re.IGNORECASE), "cak", "future-reduction"),
    (re.compile(r"ecek$", re.IGNORECASE), "cek", "future-reduction"),
    (re.compile(r"acağ", re.IGNORECASE), "cağ", "future-reduction"),
    (re.compile(r"eceğ", re.IGNORECASE), "ceğ", "future-reduction"),
    # Progressive tense colloquial elision (-ıyor -> -ıyo, -ıyorum -> -ıyom)
    (re.compile(r"([ıiuü])yorum$", re.IGNORECASE), r"\1yom", "progressive-spoken-elision"),
    (re.compile(r"([ıiuü])yorsun$", re.IGNORECASE), r"\1yon", "progressive-spoken-elision"),
    (re.compile(r"([ıiuü])yoruz$", re.IGNORECASE), r"\1yoz", "progressive-spoken-elision"),
    (re.compile(r"([ıiuü])yor$", re.IGNORECASE), r"\1yo", "progressive-elision"),
    # Spoken word elisions (burada -> burda, nerede -> nerde, içeriye -> içeri)
    (re.compile(r"urada$", re.IGNORECASE), "urda", "spoken-urda"),
    (re.compile(r"erede$", re.IGNORECASE), "erde", "spoken-erde"),
    (re.compile(r"nasıl$", re.IGNORECASE), "nası", "spoken-nası"),
]

# --- 4. MORPHOPHONOLOGICAL PATTERNS ---
# Vowel harmony violations, consonant softening/hardening violations, vowel dropping
_MORPH_PATTERNS = [
    # Plural harmony violations: -lar -> -ler, -ler -> -lar
    (re.compile(r"lar$", re.IGNORECASE), "ler", "vowel-harmony-plural"),
    (re.compile(r"ler$", re.IGNORECASE), "lar", "vowel-harmony-plural"),
    # Case harmony violations: -dan -> -den, -den -> -dan
    (re.compile(r"dan$", re.IGNORECASE), "den", "vowel-harmony-case"),
    (re.compile(r"den$", re.IGNORECASE), "dan", "vowel-harmony-case"),
    # Suffix harmony: -da -> -de, -de -> -da
    (re.compile(r"([aıou][^aeıioöuü]*)da$", re.IGNORECASE), r"\1de", "vowel-harmony-locative"),
    (re.compile(r"([eiöü][^aeıioöuü]*)de$", re.IGNORECASE), r"\1da", "vowel-harmony-locative"),
    # Consonant hardening violations: -tı/-ti/-tu/-tü -> -dı/-di/-du/-dü after unvoiced
    (re.compile(r"([fstkçşhp])tı$", re.IGNORECASE), r"\1dı", "hardening-violation"),
    (re.compile(r"([fstkçşhp])ti$", re.IGNORECASE), r"\1di", "hardening-violation"),
    (re.compile(r"([fstkçşhp])tu$", re.IGNORECASE), r"\1du", "hardening-violation"),
    (re.compile(r"([fstkçşhp])tü$", re.IGNORECASE), r"\1dü", "hardening-violation"),
    (re.compile(r"([fstkçşhp])tan$", re.IGNORECASE), r"\1dan", "hardening-violation"),
    (re.compile(r"([fstkçşhp])ten$", re.IGNORECASE), r"\1den", "hardening-violation"),
    (re.compile(r"([fstkçşhp])ta$", re.IGNORECASE), r"\1da", "hardening-violation"),
    (re.compile(r"([fstkçşhp])te$", re.IGNORECASE), r"\1de", "hardening-violation"),
    # Consonant softening failures (kitabı -> kitapı, çocuğun -> çocukun, ağacı -> ağaçı)
    (re.compile(r"b([aeıioöuü][a-zçğıöşü]*)$", re.IGNORECASE), r"p\1", "softening-failure-b->p"),
    (re.compile(r"c([aeıioöuü][a-zçğıöşü]*)$", re.IGNORECASE), r"ç\1", "softening-failure-c->ç"),
    (re.compile(r"ğ([aeıioöuü][a-zçğıöşü]*)$", re.IGNORECASE), r"k\1", "softening-failure-ğ->k"),
    # Vowel elision omissions (aklı -> akılı, şehre -> şehire, boynu -> boyunu, karnı -> karını)
    (re.compile(r"klı$", re.IGNORECASE), "kılı", "elision-omission-akıl"),
    (re.compile(r"hre$", re.IGNORECASE), "hire", "elision-omission-şehir"),
    (re.compile(r"hrin", re.IGNORECASE), "hirin", "elision-omission-şehir"),
    (re.compile(r"ynu$", re.IGNORECASE), "yunu", "elision-omission-boyun"),
    (re.compile(r"mrü$", re.IGNORECASE), "mürü", "elision-omission-ömür"),
    (re.compile(r"rnu$", re.IGNORECASE), "runu", "elision-omission-burun"),
    (re.compile(r"rnı$", re.IGNORECASE), "rını", "elision-omission-karın"),
]

# --- 5. ORTHOGRAPHY (COMPOUND SPACING & SEPARATE PARTICLES) ---
# Most frequent Turkish orthography split/merge mistakes
ORTHOGRAPHY_PAIRS = [
    # (gold, typo, note)
    ("her şey", "herşey", "spacing-merge-hersey"),
    ("her şeyi", "herşeyi", "spacing-merge-hersey"),
    ("her şeyin", "herşeyin", "spacing-merge-hersey"),
    ("her şeyde", "herşeyde", "spacing-merge-hersey"),
    ("her şeyden", "herşeyden", "spacing-merge-hersey"),
    ("birkaç", "bir kaç", "spacing-split-birkac"),
    ("birkaçını", "bir kaçını", "spacing-split-birkac"),
    ("birçok", "bir çok", "spacing-split-bircok"),
    ("birçoğu", "bir çoğu", "spacing-split-bircok"),
    ("biraz", "bir az", "spacing-split-biraz"),
    ("birtakım", "bir takım", "spacing-split-birtakim"),
    ("hiçbir", "hiç bir", "spacing-split-hicbir"),
    ("hiçbiri", "hiç biri", "spacing-split-hicbir"),
    ("hiçbirini", "hiç birini", "spacing-split-hicbir"),
    ("hiçbir şey", "hiçbirşey", "spacing-split-hicbirsey"),
    ("fark etti", "farketti", "spacing-merge-farketti"),
    ("fark etmek", "farketmek", "spacing-merge-farketmek"),
    ("terk etti", "terketti", "spacing-merge-terketti"),
    ("terk etmek", "terketmek", "spacing-merge-terketmek"),
    ("ayırt etmek", "ayırdetmek", "spacing-merge-ayırdetmek"),
    ("ayırt etti", "ayırdetti", "spacing-merge-ayırdetmek"),
    ("sağ ol", "sağol", "spacing-merge-sagol"),
    ("sağ olun", "sağolun", "spacing-merge-sagolun"),
    ("hoşça kal", "hoşçakal", "spacing-merge-hoscakal"),
    ("hoş geldin", "hoşgeldin", "spacing-merge-hosgeldin"),
    ("hoş geldiniz", "hoşgeldiniz", "spacing-merge-hosgeldiniz"),
    ("yoksa", "yok sa", "spacing-split-yoksa"),
    ("oysa", "oy sa", "spacing-split-oysa"),
    ("halbuki", "hal bu ki", "spacing-split-halbuki"),
    ("mademki", "madem ki", "spacing-split-mademki"),
    ("çünkü", "çün ki", "spacing-split-cunku"),
    ("özveri", "öz veri", "spacing-split-ozveri"),
    ("baskıevi", "baskı evi", "spacing-split-evi"),
    ("yayınevi", "yayın evi", "spacing-split-evi"),
    ("öğretmenevi", "öğretmen evi", "spacing-split-evi"),
    ("gözlemevi", "gözlem evi", "spacing-split-evi"),
    ("başrol", "baş rol", "spacing-split-basrol"),
    ("başhekim", "baş hekim", "spacing-split-bashekim"),
    ("başkomiser", "baş komiser", "spacing-split-baskomiser"),
    ("başkent", "baş kent", "spacing-split-baskent"),
    ("havaalanı", "hava alanı", "spacing-split-havaalani"),
    ("denizaltı", "deniz altı", "spacing-split-denizalti"),
    ("akşamüstü", "akşam üstü", "spacing-split-aksamustu"),
    ("ayaküstü", "ayak üstü", "spacing-split-ayakustu"),
    ("suçüstü", "suç üstü", "spacing-split-sucustu"),
    ("olağanüstü", "olağan üstü", "spacing-split-olaganustu"),
    ("yüzüstü", "yüz üstü", "spacing-split-yuzustu"),
    ("öngörü", "ön görü", "spacing-split-ongoru"),
    ("öngörmek", "ön görmek", "spacing-split-ongormek"),
]

# --- 6. MUTATOR FUNCTIONS ---

def mutate_keyboard_levenshtein(word: str, rng):
    """Apply one realistic Damerau-Levenshtein keyboard edit:
    1. Substitution: replace with QWERTY/F neighbor.
    2. Omission: delete one character (double letter, internal consonant/vowel).
    3. Insertion: duplicate character or insert keyboard neighbor.
    4. Transposition: swap two adjacent characters.
    """
    w = word.strip()
    if len(w) < 2:
        return None

    op = rng.choices(
        ["sub", "omit", "insert", "trans"],
        weights=[0.45, 0.25, 0.15, 0.15],
        k=1
    )[0]

    low = w.lower()

    if op == "sub":
        candidates = []
        for i, ch in enumerate(low):
            for nbr in KEY_NEIGHBORS.get(ch, ()):
                if nbr != ch:
                    candidates.append((i, nbr))
        if not candidates:
            return None
        i, nbr = rng.choice(candidates)
        nbr_char = nbr.upper() if w[i].isupper() else nbr
        inp = w[:i] + nbr_char + w[i + 1:]
        return inp, w, f"key-sub:{w[i]}->{nbr_char}"

    elif op == "omit":
        double_positions = [i for i in range(len(w) - 1) if low[i] == low[i + 1]]
        if double_positions and rng.random() < 0.60:
            i = rng.choice(double_positions)
            inp = w[:i] + w[i + 1:]
            return inp, w, f"key-omit-double:{w[i]}"
        idx_pool = list(range(1, len(w))) if len(w) > 2 else list(range(len(w)))
        i = rng.choice(idx_pool)
        inp = w[:i] + w[i + 1:]
        return inp, w, f"key-omit:{w[i]}"

    elif op == "insert":
        if rng.random() < 0.50:
            i = rng.randrange(len(w))
            inp = w[:i] + w[i] + w[i:]
            return inp, w, f"key-insert-repeat:{w[i]}"
        else:
            candidates = []
            for i, ch in enumerate(low):
                for nbr in KEY_NEIGHBORS.get(ch, ()):
                    candidates.append((i, nbr))
            if not candidates:
                return None
            i, nbr = rng.choice(candidates)
            nbr_char = nbr.upper() if w[i].isupper() else nbr
            inp = w[:i] + nbr_char + w[i:]
            return inp, w, f"key-insert-nbr:{nbr_char}"

    elif op == "trans":
        i = rng.randrange(len(w) - 1)
        if low[i] == low[i + 1]:
            return None
        inp = w[:i] + w[i + 1] + w[i] + w[i + 2:]
        return inp, w, f"key-trans:{w[i]}{w[i+1]}->{w[i+1]}{w[i]}"

    return None


def mutate_diacritic_ascii(word: str, rng):
    """Fold Turkish diacritic letters to ASCII equivalents.
    Supports single-fold (partial) and all-fold (full ASCII).
    """
    w = word.strip()
    low = w.lower()
    positions = [i for i, ch in enumerate(low) if ch in DIACRITIC_FOLDS]
    if not positions:
        return None

    if len(positions) > 1 and rng.random() < 0.35:
        chars = list(w)
        for i in positions:
            target = DIACRITIC_FOLDS[low[i]]
            chars[i] = target.upper() if w[i].isupper() else target
        inp = "".join(chars)
        if inp == w:
            return None
        return inp, w, "fold:full-ascii"
    else:
        i = rng.choice(positions)
        folded = DIACRITIC_FOLDS[low[i]]
        folded_char = folded.upper() if w[i].isupper() else folded
        inp = w[:i] + folded_char + w[i + 1:]
        if inp == w:
            return None
        return inp, w, f"fold:{w[i]}->{folded_char}"


def mutate_phonetic_speech(word: str, rng):
    """Apply phonetic metathesis, silent-ğ deletion, and colloquial speech shifts."""
    w = word.strip()
    low = w.lower()
    applicable = [
        (pat, repl, name) for pat, repl, name in _PHONETIC_PATTERNS
        if pat.search(low)
    ]
    if not applicable:
        return None
    pat, repl, name = rng.choice(applicable)
    inp = pat.sub(repl, low, count=1)
    if inp == low:
        return None
    if w and w[0].isupper() and len(inp) > 0:
        inp = inp[0].upper() + inp[1:]
    return inp, w, name


def mutate_morphophonological(word: str, rng):
    """Apply vowel harmony, consonant hardening/softening, or vowel elision errors."""
    w = word.strip()
    low = w.lower()
    applicable = [
        (pat, repl, name) for pat, repl, name in _MORPH_PATTERNS
        if pat.search(low)
    ]
    if not applicable:
        return None
    pat, repl, name = rng.choice(applicable)
    inp = pat.sub(repl, low, count=1)
    if inp == low:
        return None
    if w and w[0].isupper() and len(inp) > 0:
        inp = inp[0].upper() + inp[1:]
    return inp, w, name


def mutate_circumflex(word: str, rng):
    """Remove or misplace circumflex (â, î, û -> a, i, u)."""
    w = word.strip()
    low = w.lower()
    circumflex_chars = {"â": "a", "î": "i", "û": "u"}
    positions = [i for i, ch in enumerate(low) if ch in circumflex_chars]
    if not positions:
        return None
    i = rng.choice(positions)
    repl = circumflex_chars[low[i]]
    repl_char = repl.upper() if w[i].isupper() else repl
    inp = w[:i] + repl_char + w[i + 1:]
    if inp == w:
        return None
    return inp, w, f"circumflex:{w[i]}->{repl_char}"


# --- 7. BACKWARDS-COMPATIBILITY ALIASES ---
def mutate_keyboard(word: str, rng):
    """Adjacent-key substitution on keyboard layout (exact length preserved)."""
    low = word.lower()
    candidates = []
    for i, ch in enumerate(low):
        for nbr in KEY_NEIGHBORS.get(ch, ()):
            if nbr != ch:
                candidates.append((i, nbr))
    if not candidates:
        return None
    i, nbr = rng.choice(candidates)
    nbr_char = nbr.upper() if word[i].isupper() else nbr
    inp = word[:i] + nbr_char + word[i + 1:]
    return inp, word, f"key-sub:{word[i]}->{nbr_char}"


def mutate_diacritic(word: str, rng):
    """Diacritic fold mutation."""
    return mutate_diacritic_ascii(word, rng)


def mutate_phonetic(word: str, rng):
    """Phonetic speech/metathesis mutation."""
    return mutate_phonetic_speech(word, rng)

