import sys, io, re
from collections import Counter, defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

report = """  - Input: '5abağınızın' | Expected (Gold): 'tabağınızın'
  - Input: '5adabileceği' | Expected (Gold): 'tadabileceği'
  - Input: '6aramayabilirler' | Expected (Gold): 'yaramayabilirler'
  - Input: '6eknedekileri' | Expected (Gold): 'teknedekileri'
  - Input: '6oktan' | Expected (Gold): 'Yoktan'
  - Input: '6uhafliklari' | Expected (Gold): 'TUHAFLIKLARI'
  - Input: '6ığınlarındaki' | Expected (Gold): 'yığınlarındaki'
  - Input: 'Ademci' | Expected (Gold): 'Âdemci'
  - Input: 'Celalilik' | Expected (Gold): 'Celâlilik'
  - Input: 'Computer' | Expected (Gold): ''
  - Input: 'Egilim' | Expected (Gold): 'Eğilim'
  - Input: 'Elazığlılık' | Expected (Gold): 'Elâzığlılık'
  - Input: 'Turunun' | Expected (Gold): 'Türünün'
  - Input: 'Yasanan' | Expected (Gold): 'Yaşanan'
  - Input: 'a5ttırıcılardan' | Expected (Gold): 'arttırıcılardan'
  - Input: 'acizleşebilme' | Expected (Gold): 'âcizleşebilme'
  - Input: 'acizlik' | Expected (Gold): 'âcizlik'
  - Input: 'aglarla' | Expected (Gold): 'ağlarla'
  - Input: 'akrabala5ınızda' | Expected (Gold): 'akrabalarınızda'
  - Input: 'alemşümullük' | Expected (Gold): 'âlemşümullük'
  - Input: 'alimlik' | Expected (Gold): 'âlimlik'
  - Input: 'aliyyülala' | Expected (Gold): 'aliyyülâlâ'
  - Input: 'amalık' | Expected (Gold): 'âmâlık'
  - Input: 'aq7ascope' | Expected (Gold): 'Aquascope'
  - Input: 'arasındakile4e' | Expected (Gold): 'arasındakilere'
  - Input: 'ayrın5ılardan' | Expected (Gold): 'ayrıntılardan'
  - Input: 'ayırabili4ler' | Expected (Gold): 'ayırabilirler'
  - Input: 'azal6mamız' | Expected (Gold): 'azaltmamız'
  - Input: 'aşmadım' | Expected (Gold): 'almadım'
  - Input: 'aşıkane' | Expected (Gold): 'âşıkane'
  - Input: 'aşıklı' | Expected (Gold): 'âşıklı'
  - Input: 'aşıklık' | Expected (Gold): 'âşıklık'
  - Input: 'aşıktaş' | Expected (Gold): 'âşıktaş'
  - Input: 'b7laşsa' | Expected (Gold): 'bulaşsa'
  - Input: 'ba4izdi' | Expected (Gold): 'barizdi'
  - Input: 'bakabilec4ği' | Expected (Gold): 'bakabileceği'
  - Input: 'basili' | Expected (Gold): 'basılı'
  - Input: 'bastırma7a' | Expected (Gold): 'bastırmaya'
  - Input: 'batıni' | Expected (Gold): 'Bâtıni'
  - Input: 'başa5ma' | Expected (Gold): 'başarma'
  - Input: 'beniadem' | Expected (Gold): 'beniâdem'
  - Input: 'beslenebildikle4i' | Expected (Gold): 'beslenebildikleri'
  - Input: 'boynunuz7n' | Expected (Gold): 'boynunuzun'
  - Input: 'boynız' | Expected (Gold): 'boynuz'
  - Input: 'bundam' | Expected (Gold): 'Bundan'
  - Input: 'bölünebilec4ği' | Expected (Gold): 'bölünebileceği'
  - Input: 'c4hennem' | Expected (Gold): 'cehennem'
  - Input: 'cesar3tlerinden' | Expected (Gold): 'cesaretlerinden'
  - Input: 'd4nizaltısının' | Expected (Gold): 'denizaltısının'
  - Input: 'dahilik' | Expected (Gold): 'dâhilik'
  - Input: 'dahiyane' | Expected (Gold): 'dâhiyane'
  - Input: 'derinlikle4i' | Expected (Gold): 'derinlikleri'
  - Input: 'dizisind3' | Expected (Gold): 'dizisinde'
  - Input: 'dokumuydu' | Expected (Gold): 'dökümüydü'
  - Input: 'el3ktrotlardan' | Expected (Gold): 'elektrotlardan'
  - Input: 'erfur6' | Expected (Gold): 'Erfurt'
  - Input: 'etkili7orlar' | Expected (Gold): 'etkiliyorlar'
  - Input: 'etkiliy0r' | Expected (Gold): 'etkiliyor'
  - Input: 'ficin9' | Expected (Gold): 'Ficino'
  - Input: 'ge6irilebileceği' | Expected (Gold): 'getirilebileceği'
  - Input: 'geleceğinizin' | Expected (Gold): 'Geleceğimizin'
  - Input: 'ger3kiyor' | Expected (Gold): 'gerekiyor'
  - Input: 'gizlenebiliy9rlardı' | Expected (Gold): 'gizlenebiliyorlardı'
  - Input: 'gö5üntülenmiş' | Expected (Gold): 'görüntülenmiş'
  - Input: 'görüntülerinsen' | Expected (Gold): 'görüntülerinden'
  - Input: 'göstergelerind3n' | Expected (Gold): 'göstergelerinden'
  - Input: 'gülgun' | Expected (Gold): 'gülgûn'
  - Input: 'günaşık' | Expected (Gold): 'günâşık'
  - Input: 'gıdala5ınızın' | Expected (Gold): 'Gıdalarınızın'
  - Input: 'hakimevi' | Expected (Gold): 'hâkimevi'
  - Input: 'hakimiyet' | Expected (Gold): 'hâkimiyet'
  - Input: 'hakimlik' | Expected (Gold): 'hâkimlik'
  - Input: 'hakkısükut' | Expected (Gold): 'hakkısükût'
  - Input: 'halele5inde' | Expected (Gold): 'halelerinde'
  - Input: 'halsizleşmek' | Expected (Gold): 'hâlsizleşmek'
  - Input: 'harcıalem' | Expected (Gold): 'harcıâlem'
  - Input: 'hayasız' | Expected (Gold): 'hayâsız'
  - Input: 'hayasızca' | Expected (Gold): 'hayâsızca'
  - Input: 'hayasızcasına' | Expected (Gold): 'hayâsızcasına'
  - Input: 'hazırla6abilecekleri' | Expected (Gold): 'hazırlayabilecekleri'
  - Input: 'hemhallik' | Expected (Gold): 'hemhâllik'
  - Input: 'hüc4elerimizde' | Expected (Gold): 'hücrelerimizde'
  - Input: 'ilkim' | Expected (Gold): 'ilkin'
  - Input: 'im0ulslarımızı' | Expected (Gold): 'impulslarımızı'
  - Input: 'indirebiliy9rsunuz' | Expected (Gold): 'indirebiliyorsunuz'
  - Input: 'islemesi' | Expected (Gold): 'işlemesi'
  - Input: 'islemeyle' | Expected (Gold): 'işlemeyle'
  - Input: 'istemeyebilecekl4ri' | Expected (Gold): 'istemeyebilecekleri'
  - Input: 'içindekile5in' | Expected (Gold): 'içindekilerin'
  - Input: 'işar3tlerden' | Expected (Gold): 'işaretlerden'
  - Input: 'k4çilerinizi' | Expected (Gold): 'Keçilerinizi'
  - Input: 'ka5ıştırmasını' | Expected (Gold): 'karıştırmasını'
  - Input: 'karsızca' | Expected (Gold): 'kârsızca'
  - Input: 'kasi5eritlerden' | Expected (Gold): 'Kasiteritlerden'
  - Input: 'katabilirs4niz' | Expected (Gold): 'katabilirseniz'
  - Input: 'katilin' | Expected (Gold): 'katılın'
  - Input: 'komş7larınız' | Expected (Gold): 'Komşularınız'
  - Input: 'konakçı7ı' | Expected (Gold): 'konakçıyı'
  - Input: 'kri̇yoj3ni̇ni̇n' | Expected (Gold): 'KRİYOJENİNİN'
  - Input: 'kullanılabilec3ğini' | Expected (Gold): 'kullanılabileceğini'
  - Input: 'kuvve5lendirdiğini' | Expected (Gold): 'kuvvetlendirdiğini'
  - Input: 'kökeleştirmek' | Expected (Gold): 'köleleştirmek'
  - Input: 'kümen' | Expected (Gold): 'Lümen'
  - Input: 'm4kiklerinden' | Expected (Gold): 'Mekiklerinden'
  - Input: 'mahkumane' | Expected (Gold): 'mahkûmane'
  - Input: 'maniasız' | Expected (Gold): 'mâniasız'
  - Input: 'mefkure' | Expected (Gold): 'mefkûre'
  - Input: 'mefkureci' | Expected (Gold): 'mefkûreci'
  - Input: 'melekut' | Expected (Gold): 'melekût'
  - Input: 'meşkuk' | Expected (Gold): 'meşkûk'
  - Input: 'mikro0lastiklere' | Expected (Gold): 'Mikroplastiklere'
  - Input: 'mu6fağımızdaki' | Expected (Gold): 'mutfağımızdaki'
  - Input: 'neokorteks4' | Expected (Gold): 'neokortekse'
  - Input: 'nörotransmitt3ri' | Expected (Gold): 'nörotransmitteri'
  - Input: 'oldurdu' | Expected (Gold): 'öldürdü'
  - Input: 'oldurdunuz' | Expected (Gold): 'öldürdünüz'
  - Input: 'oluşt8rduğu' | Expected (Gold): 'Oluşturduğu'
  - Input: 'ormanla5ımızı' | Expected (Gold): 'Ormanlarımızı'
  - Input: 'paraşütle4den' | Expected (Gold): 'paraşütlerden'
  - Input: 'piramid3' | Expected (Gold): 'piramide'
  - Input: 'puls4' | Expected (Gold): 'Pulse'
  - Input: 're5inalarımızdaki' | Expected (Gold): 'retinalarımızdaki'
  - Input: 'reddihakim' | Expected (Gold): 'reddihâkim'
  - Input: 'roketlerind4n' | Expected (Gold): 'roketlerinden'
  - Input: 'rüku' | Expected (Gold): 'rükû'
  - Input: 's7ları' | Expected (Gold): 'suları'
  - Input: 'sabi5se' | Expected (Gold): 'sabitse'
  - Input: 'sekilden' | Expected (Gold): 'şekilden'
  - Input: 'sekillendirin' | Expected (Gold): 'şekillendirin'
  - Input: 'seçicile5dir' | Expected (Gold): 'seçicilerdir'
  - Input: 'sol7canı' | Expected (Gold): 'solucanı'
  - Input: 'sureyi' | Expected (Gold): 'süreyi'
  - Input: 'sükun' | Expected (Gold): 'sükûn'
  - Input: 'sükunetli' | Expected (Gold): 'sükûnetli'
  - Input: 'sükut' | Expected (Gold): 'sükût'
  - Input: 'sükuti' | Expected (Gold): 'sükûti'
  - Input: 'sını4ında' | Expected (Gold): 'sınırında'
  - Input: 't3lefonlarimizi' | Expected (Gold): 'TELEFONLARIMIZI'
  - Input: 't4pkimelerinden' | Expected (Gold): 'tepkimelerinden'
  - Input: 'teknolojilerinsen' | Expected (Gold): 'teknolojilerinden'
  - Input: 'teknoloji̇le5i̇nden' | Expected (Gold): 'TEKNOLOJİLERİNDEN'
  - Input: 'telkihler' | Expected (Gold): 'telkinler'
  - Input: 'toplayabilm3miz' | Expected (Gold): 'toplayabilmemiz'
  - Input: 'topraklarınsan' | Expected (Gold): 'topraklarından'
  - Input: 'topyekun' | Expected (Gold): 'topyekûn'
  - Input: 'tu6turulmuştur' | Expected (Gold): 'tutturulmuştur'
  - Input: 'tüke6meyenlerden' | Expected (Gold): 'tüketmeyenlerden'
  - Input: 'tüple4i' | Expected (Gold): 'tüpleri'
  - Input: 'uyd8ramıyor' | Expected (Gold): 'uyduramıyor'
  - Input: 'uydurma7ı' | Expected (Gold): 'uydurmayı'
  - Input: 'uygulayabilec3kleri' | Expected (Gold): 'uygulayabilecekleri'
  - Input: 'varislik' | Expected (Gold): 'vârislik'
  - Input: 'y8tacak' | Expected (Gold): 'YUTACAK'
  - Input: 'yadalarda' | Expected (Gold): 'yasalarda'
  - Input: 'yaran' | Expected (Gold): 'yâran'
  - Input: 'yasamazken' | Expected (Gold): 'yaşamazken'
  - Input: 'yekun' | Expected (Gold): 'yekûn'
  - Input: 'yeriyi' | Expected (Gold): 'geriyi'
  - Input: 'yortular' | Expected (Gold): 'tortular'
  - Input: 'yudumla4ken' | Expected (Gold): 'yudumlarken'
  - Input: 'yü4ütebileceği' | Expected (Gold): 'yürütebileceği'
  - Input: 'zi4kon' | Expected (Gold): 'Zirkon'
  - Input: 'ç3kirdeklerinin' | Expected (Gold): 'çekirdeklerinin'
  - Input: 'çak6ığında' | Expected (Gold): 'çaktığında'
  - Input: 'çalışılabileceğ' | Expected (Gold): 'çalışılabileceği'
  - Input: 'çekiliy0r' | Expected (Gold): 'çekiliyor'
  - Input: 'öz3lliklerse' | Expected (Gold): 'özelliklerse'
  - Input: 'üreyebiliyorla4' | Expected (Gold): 'üreyebiliyorlar'
  - Input: 'ısı6ıcılarından' | Expected (Gold): 'ısıtıcılarından'"""

fn_matches = re.findall(r"Input:\s*'([^']+)'\s*\|\s*Expected \(Gold\):\s*'([^']*)'", report)

cats = defaultdict(list)
for inp, gold in fn_matches:
    unhat_gold = gold.replace('â','a').replace('Â','A').replace('î','i').replace('Î','İ').replace('û','u').replace('Û','U').replace('ê','e').replace('Ê','E')

    if unhat_gold.lower() == inp.lower():
        cats['circumflex'].append((inp, gold))
    elif any(c.isdigit() for c in inp):
        cats['digit_typo'].append((inp, gold))
    elif gold == '':
        cats['foreign_noise'].append((inp, gold))
    else:
        cats['other_unflagged'].append((inp, gold))

print("=== FALSE NEGATIVES BREAKDOWN ===\n")
for cat, items in sorted(cats.items(), key=lambda x: -len(x[1])):
    print(f"[{cat}] Count: {len(items)}")
    for inp, gold in items:
        print(f"  '{inp}' -> '{gold}'")
    print()

# Now examine the "other_unflagged" more carefully
print("\n=== DETAILED 'OTHER UNFLAGGED' ANALYSIS ===\n")
for inp, gold in cats.get('other_unflagged', []):
    # Check if it's ASCII-fied Turkish (missing ş, ç, ğ, ö, ü, ı)
    is_asciified = False
    ascii_pairs = {'s':'ş', 'c':'ç', 'g':'ğ', 'o':'ö', 'u':'ü', 'i':'ı', 'I':'İ'}
    for ascii_ch, turk_ch in ascii_pairs.items():
        if ascii_ch in inp and turk_ch in gold:
            is_asciified = True
            break
    
    if is_asciified:
        subcat = "ASCII-fied Turkish (missing ş/ç/ğ/ö/ü/ı)"
    elif inp.lower() == gold.lower():
        subcat = "Case mismatch only"
    else:
        subcat = "Genuine collision / morphological over-generation"
    
    print(f"  [{subcat}] '{inp}' -> '{gold}'")
