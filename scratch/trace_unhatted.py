import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Reproduce the exact _tlc function from compile_hunspell.py
def _tlc(s):
    """Turkish lowercase (I→ı, İ→i)."""
    return s.replace('I', 'ı').replace('İ', 'i').lower()

# The authority filter at line 202:
# lexicon = [e for e in lexicon if _tlc(e.get('lemma', '')) in _authority_set]
#
# AND the authority set is built with _tlc() applied to TDK/DD words.
#
# The question: if TDK has 'hâkimiyet' and Zemberek has BOTH 'hakimiyet' AND 'hâkimiyet',
# does _tlc('hakimiyet') match _tlc('hâkimiyet')?

print("=== Testing _tlc on circumflex pairs ===\n")
pairs = [
    ("hakimiyet", "hâkimiyet"),
    ("hakimevi", "hâkimevi"),
    ("sükut", "sükût"),
    ("topyekun", "topyekûn"),
    ("mefkure", "mefkûre"),
    ("yekun", "yekûn"),
    ("aşıklık", "âşıklık"),
]

for unhatted, hatted in pairs:
    tlc_u = _tlc(unhatted)
    tlc_h = _tlc(hatted)
    print(f"  _tlc('{unhatted}') = '{tlc_u}'")
    print(f"  _tlc('{hatted}')  = '{tlc_h}'")
    print(f"  Match? {tlc_u == tlc_h}")
    print()

# So the authority set contains _tlc('hâkimiyet') = 'hâkimiyet' 
# And the Zemberek filter checks _tlc('hakimiyet') = 'hakimiyet'
# These are DIFFERENT strings! So how does 'hakimiyet' pass the filter?

# Let's check: does Zemberek actually have 'hakimiyet' as a lemma?
import json
with open("c:/gemini/turkspell/lexicons/zemberek_lexicon.json", "r", encoding="utf-8") as f:
    zemberek = json.load(f)

# Check for the 36 unhatted forms that ended up in tr.dic
unhatted_forms = [
    "alemşümullük", "alimlik", "aliyyülala", "amalık", "aşıkane", "aşıklık",
    "aşıktaş", "batıni", "beniadem", "dahiyane", "gülgun", "günaşık",
    "hakimevi", "hakimiyet", "hakimlik", "hakkısükut", "halsizleşmek",
    "harcıalem", "hayasız", "hayasızcasına", "hemhallik", "mahkumane",
    "maniasız", "mefkure", "melekut", "meşkuk", "reddihakim", "rüku",
    "sükun", "sükunetli", "sükut", "sükuti", "topyekun", "varislik",
    "yaran", "yekun"
]

print("\n=== Checking if unhatted forms exist in Zemberek lexicon ===\n")
zem_lemmas = {_tlc(e.get('lemma', '')) for e in zemberek}
zem_lemmas_raw = {e.get('lemma', '') for e in zemberek}

for uf in unhatted_forms:
    in_zem = _tlc(uf) in zem_lemmas
    # Also check if the hatted form is in zemberek
    print(f"  '{uf}': in Zemberek? {in_zem}")

# The key question: WHERE do these come from?
# If not in Zemberek and not in TDK/DD authority set, they shouldn't be in tr.dic!
# But wait - the TDK/DD injection at line 998 adds EVERY word from the authority set
# And earlier, the _strip_hat logic at line 972-1004 might transfer them

print("\n=== Checking: are these in the TDK/DD authority set? ===\n")
_raw_dir = "c:/gemini/turkspell/raw_data"
import os
_authority_set = set()
for _fname in ('tdk_pdf_words.txt', 'dil_dernegi_words.txt'):
    _fpath = os.path.join(_raw_dir, _fname)
    with open(_fpath, encoding='utf-8') as _f:
        for _line in _f:
            _w = _line.strip()
            if not _w:
                continue
            if '/' in _w:
                _head, _, _alt = _w.partition('/')
                _authority_set.add(_tlc(_head))
                _prefix = _head.rsplit(' ', 1)[0] if ' ' in _head else ''
                _authority_set.add(_tlc(f"{_prefix} {_alt}".strip()))
                continue
            _authority_set.add(_tlc(_w))

for uf in unhatted_forms:
    in_auth = _tlc(uf) in _authority_set
    in_zem = _tlc(uf) in zem_lemmas
    print(f"  '{uf}': in authority? {in_auth}, in Zemberek? {in_zem}")

# Check if the hatted forms are in zemberek
print("\n=== Checking: are HATTED forms in Zemberek? ===\n")
hatted_forms_map = {
    "alemşümullük": "âlemşümullük", "alimlik": "âlimlik", "aliyyülala": "aliyyülâlâ",
    "amalık": "âmâlık", "aşıkane": "âşıkane", "aşıklık": "âşıklık",
    "aşıktaş": "âşıktaş", "batıni": "bâtıni", "beniadem": "beniâdem",
    "dahiyane": "dâhiyane", "gülgun": "gülgûn", "günaşık": "günâşık",
    "hakimevi": "hâkimevi", "hakimiyet": "hâkimiyet", "hakimlik": "hâkimlik",
    "hakkısükut": "hakkısükût", "halsizleşmek": "hâlsizleşmek",
    "harcıalem": "harcıâlem", "hayasız": "hayâsız", "hayasızcasına": "hayâsızcasına",
    "hemhallik": "hemhâllik", "mahkumane": "mahkûmane", "maniasız": "mâniasız",
    "mefkure": "mefkûre", "melekut": "melekût", "meşkuk": "meşkûk",
    "reddihakim": "reddihâkim", "rüku": "rükû", "sükun": "sükûn",
    "sükunetli": "sükûnetli", "sükut": "sükût", "sükuti": "sükûti",
    "topyekun": "topyekûn", "varislik": "vârislik", "yaran": "yâran", "yekun": "yekûn"
}

for uf, hf in hatted_forms_map.items():
    hatted_in_zem = _tlc(hf) in zem_lemmas
    unhatted_in_zem = _tlc(uf) in zem_lemmas
    hatted_in_auth = _tlc(hf) in _authority_set
    unhatted_in_auth = _tlc(uf) in _authority_set
    
    if unhatted_in_zem or unhatted_in_auth:
        print(f"  '{uf}' -> '{hf}' | unhatted: zem={unhatted_in_zem} auth={unhatted_in_auth} | hatted: zem={hatted_in_zem} auth={hatted_in_auth}")
