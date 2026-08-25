import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Read tr.dic and build word set
with open("c:/gemini/turkspell/tr.dic", "r", encoding="utf-8") as f:
    lines = f.readlines()[1:]  # skip count line

dic_words = set()
for line in lines:
    word = line.strip().split('/')[0]
    dic_words.add(word.lower())

# Check circumflex false negatives - these are words accepted by hunspell
# because the unhatted form exists in the dictionary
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

print("=== Circumflex FN: Checking which unhatted forms exist in tr.dic ===\n")
found_in_dic = []
not_in_dic = []
for inp, gold in circumflex_fn:
    if inp.lower() in dic_words:
        found_in_dic.append((inp, gold))
    else:
        not_in_dic.append((inp, gold))

print(f"Found in tr.dic (root or inflected form accepted): {len(found_in_dic)}")
for inp, gold in found_in_dic:
    print(f"  '{inp}' is in dic -> expected '{gold}'")

print(f"\nNOT directly in tr.dic (accepted via suffix rules): {len(not_in_dic)}")
for inp, gold in not_in_dic:
    print(f"  '{inp}' NOT in dic -> expected '{gold}'")

# Also check ascii-fied Turkish words
print("\n=== ASCII-fied Turkish FN: Checking which exist in tr.dic ===\n")
ascii_fn = [
    ("Egilim", "Eğilim"), ("Turunun", "Türünün"), ("Yasanan", "Yaşanan"),
    ("aglarla", "ağlarla"), ("basili", "basılı"), ("dokumuydu", "dökümüydü"),
    ("geleceğinizin", "Geleceğimizin"), ("islemesi", "işlemesi"),
    ("islemeyle", "işlemeyle"), ("katilin", "katılın"),
    ("oldurdu", "öldürdü"), ("oldurdunuz", "öldürdünüz"),
    ("sekilden", "şekilden"), ("sekillendirin", "şekillendirin"),
    ("sureyi", "süreyi"), ("yasamazken", "yaşamazken"),
    ("çalışılabileceğ", "çalışılabileceği"),
]

for inp, gold in ascii_fn:
    in_dic = inp.lower() in dic_words
    print(f"  '{inp}' {'IN DIC' if in_dic else 'NOT IN DIC'} -> expected '{gold}'")

# Also check the "genuine collision" cases
print("\n=== Genuine Collision FN ===\n")
collision_fn = [
    ("aşmadım", "almadım"), ("boynız", "boynuz"), ("bundam", "Bundan"),
    ("görüntülerinsen", "görüntülerinden"), ("ilkim", "ilkin"),
    ("kökeleştirmek", "köleleştirmek"), ("kümen", "Lümen"),
    ("teknolojilerinsen", "teknolojilerinden"), ("telkihler", "telkinler"),
    ("topraklarınsan", "topraklarından"), ("yadalarda", "yasalarda"),
    ("yeriyi", "geriyi"), ("yortular", "tortular"),
]

for inp, gold in collision_fn:
    in_dic = inp.lower() in dic_words
    # Check if the root might be in the dic
    root_candidates = [inp[:i].lower() for i in range(3, len(inp)+1)]
    roots_found = [r for r in root_candidates if r in dic_words]
    print(f"  '{inp}' {'IN DIC' if in_dic else 'NOT IN DIC'} -> expected '{gold}' | roots in dic: {roots_found[:5]}")
