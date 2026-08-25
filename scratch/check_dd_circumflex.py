import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Load Dil Derneği wordlist
dd_words = set()
with open("c:/gemini/turkspell/raw_data/dil_dernegi_words.txt", "r", encoding="utf-8") as f:
    for line in f:
        w = line.strip()
        if w:
            dd_words.add(w)
            dd_words.add(w.lower())

print(f"Dil Derneği wordlist: {len(dd_words)} entries (incl. lowercased)\n")

# All 46 circumflex false negatives: (unhatted_input, expected_gold)
circumflex_fn = [
    ("Ademci", "Âdemci"), ("Celalilik", "Celâlilik"), ("Elazığlılık", "Elâzığlılık"),
    ("acizleşebilme", "âcizleşebilme"), ("acizlik", "âcizlik"),
    ("alemşümullük", "âlemşümullük"), ("alimlik", "âlimlik"),
    ("aliyyülala", "aliyyülâlâ"), ("amalık", "âmâlık"),
    ("aşıkane", "âşıkane"), ("aşıklı", "âşıklı"),
    ("aşıklık", "âşıklık"), ("aşıktaş", "âşıktaş"),
    ("batıni", "Bâtıni"), ("beniadem", "beniâdem"),
    ("dahilik", "dâhilik"), ("dahiyane", "dâhiyane"),
    ("gülgun", "gülgûn"), ("günaşık", "günâşık"),
    ("hakimevi", "hâkimevi"), ("hakimiyet", "hâkimiyet"), ("hakimlik", "hâkimlik"),
    ("hakkısükut", "hakkısükût"), ("halsizleşmek", "hâlsizleşmek"),
    ("harcıalem", "harcıâlem"), ("hayasız", "hayâsız"),
    ("hayasızca", "hayâsızca"), ("hayasızcasına", "hayâsızcasına"),
    ("hemhallik", "hemhâllik"), ("karsızca", "kârsızca"),
    ("mahkumane", "mahkûmane"), ("maniasız", "mâniasız"),
    ("mefkure", "mefkûre"), ("mefkureci", "mefkûreci"),
    ("melekut", "melekût"), ("meşkuk", "meşkûk"),
    ("reddihakim", "reddihâkim"), ("rüku", "rükû"),
    ("sükun", "sükûn"), ("sükunetli", "sükûnetli"),
    ("sükut", "sükût"), ("sükuti", "sükûti"),
    ("topyekun", "topyekûn"), ("varislik", "vârislik"),
    ("yaran", "yâran"), ("yekun", "yekûn"),
]

print("=" * 100)
print(f"{'Unhatted Input':<30} {'Expected Gold':<30} {'Unhatted in DD?':<18} {'Gold in DD?':<18}")
print("=" * 100)

unhatted_in_dd = 0
gold_in_dd = 0
both_in_dd = 0
neither_in_dd = 0

for inp, gold in circumflex_fn:
    inp_in = inp in dd_words or inp.lower() in dd_words
    gold_in = gold in dd_words or gold.lower() in dd_words
    
    inp_mark = "✅ YES" if inp_in else "❌ NO"
    gold_mark = "✅ YES" if gold_in else "❌ NO"
    
    if inp_in:
        unhatted_in_dd += 1
    if gold_in:
        gold_in_dd += 1
    if inp_in and gold_in:
        both_in_dd += 1
    if not inp_in and not gold_in:
        neither_in_dd += 1
    
    print(f"  {inp:<28} {gold:<28} {inp_mark:<18} {gold_mark:<18}")

print("=" * 100)
print(f"\nSummary:")
print(f"  Unhatted form in DD: {unhatted_in_dd}/{len(circumflex_fn)}")
print(f"  Gold (hatted) form in DD: {gold_in_dd}/{len(circumflex_fn)}")
print(f"  BOTH in DD: {both_in_dd}/{len(circumflex_fn)}")
print(f"  NEITHER in DD: {neither_in_dd}/{len(circumflex_fn)}")

# Show cases where unhatted IS in DD but gold is NOT 
print(f"\n--- Unhatted in DD but Gold NOT in DD (DD prefers unhatted) ---")
for inp, gold in circumflex_fn:
    inp_in = inp in dd_words or inp.lower() in dd_words
    gold_in = gold in dd_words or gold.lower() in dd_words
    if inp_in and not gold_in:
        print(f"  '{inp}' (in DD) vs '{gold}' (NOT in DD)")

print(f"\n--- Gold in DD but Unhatted NOT in DD (safe to remove unhatted) ---")
safe_remove = []
for inp, gold in circumflex_fn:
    inp_in = inp in dd_words or inp.lower() in dd_words
    gold_in = gold in dd_words or gold.lower() in dd_words
    if not inp_in and gold_in:
        safe_remove.append((inp, gold))
        print(f"  '{inp}' (NOT in DD) vs '{gold}' (in DD)")
print(f"  Total: {len(safe_remove)}")

print(f"\n--- BOTH in DD (DD has both forms) ---")
for inp, gold in circumflex_fn:
    inp_in = inp in dd_words or inp.lower() in dd_words
    gold_in = gold in dd_words or gold.lower() in dd_words
    if inp_in and gold_in:
        print(f"  '{inp}' (in DD) AND '{gold}' (in DD)")

print(f"\n--- NEITHER in DD ---")
for inp, gold in circumflex_fn:
    inp_in = inp in dd_words or inp.lower() in dd_words
    gold_in = gold in dd_words or gold.lower() in dd_words
    if not inp_in and not gold_in:
        print(f"  '{inp}' (NOT in DD) AND '{gold}' (NOT in DD)")
