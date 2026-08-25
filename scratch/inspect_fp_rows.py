import csv, sys, io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE = Path('c:/gemini/turkspell-benchmarks')
DATA_DIR = BASE / 'data'

fps_v1 = [
    'acımtrak', 'alicenaplığına', 'anfim', 'apaçiyi', 'arzedecek', 'arzetmediği',
    'bollucadaki', 'bızız', 'dayıcık', 'demiryollarımıza', 'dilerini', 'dinazorlarla',
    'düopol', 'düzenlicem', 'dışardaysa', 'edilememezlik', 'ekincikte', 'emrindeymiş',
    'entelijansiyasını', 'entellektüellik', 'estetisyen', 'evsahipliğinde', 'eşkalinden',
    'eşkiyalığa', 'guava', 'gölalan', 'güzergaha', 'hakimiyetleriyle', 'harekatından',
    'homeopatiyi', 'hoverkraft', 'hulunun', 'ihtilallerde', 'ilmuhaberleri', 'irenim',
    'istimlakten', 'içgüveysi', 'içiçeydi', 'işleticiliği', 'kanapeye', 'karakoy',
    'klavuza', 'konservatuarların', 'laboratuarların', 'mahkumiyetlerden', 'mağdurelerle',
    'meyvaların', 'moronu', 'müşahadesine', 'ninecik', 'ondokuzu', 'rehneden',
    'ribaundlardaki', 'santraforu', 'sevkedeceği', 'sevkedildiğini', 'sevkedileceği',
    'sevkedilen', 'sinevizyondaki', 'sunarı', 'suyumuzla', 'sükunette', 'süpermenden',
    'tanırının', 'tilaveti', 'tuzukuru', 'uzarın', 'volatilite', 'vücuduz',
    'yanyanayken', 'çizburger', 'öğrendimse', 'şarlarını', 'şikayetnamede'
]

fps_v2 = [
    'abdülbari', 'adahan', 'akyıl', 'aldımsa', 'amanullah', 'anayasasınca', 'andiçmemesi',
    'apaçi', 'arsen', 'aslolarak', 'babamlarda', 'bahira', 'bakırtaş', 'başedemiyorum',
    'başet', 'bera', 'berksu', 'besl', 'bidil', 'binay', 'bint', 'bulyonları',
    'celaleddin', 'cercis', 'derdindeler', 'değiştokuşu', 'dgm', 'dolarizasyonda',
    'dvdsindeki', 'dökümanını', 'enver', 'erel', 'erginsoy', 'fedakarlığın', 'feyzli',
    'fiesta', 'flarmoni', 'forkliftte', 'gemicikleri', 'geçirmezlik', 'gölbek',
    'gülennur', 'hafaza', 'hapisanelerin', 'hasılatın', 'hayme', 'haşim',
    'hindistanceviz', 'hiss', 'hoşgörmesi', 'hucurat', 'içgüveysi', 'kadak', 'kanber',
    'kentkart', 'kişilerdik', 'kolonizasyonu', 'korint', 'kuds', 'kurtbağr',
    'küsüratını', 'las', 'lori', 'mahke', 'mamüle', 'menacer', 'milliyeye', 'monica',
    'müdebber', 'mırl', 'necid', 'nitritli', 'nurmelek', 'ogan', 'oilden', 'plutonyum',
    'punk', 'rafia', 'redded', 'reset', 'rock', 'sahtekara', 'sahtekarla', 'sardinya',
    'sarkozy', 'saru', 'sağınç', 'script', 'sefertas', 'show', 'simay', 'sumeroloji',
    'sözediyorsunuz', 'sıv', 'tanbay', 'tandoğdu', 'temyizen', 'terörize',
    'teşkilatıesasiye', 'ttk', 'turbay', 'tvde', 'tövbekarlar', 'velayete', 'yavuzhan',
    'yolağz', 'ziyacığım', 'çamsakız', 'çıkamamalı', 'öho', 'üstek', 'ıcığını', 'ıslahev'
]

print("V1 dataset row matching for false positives:")
for filename in ['official_test_v1_clean.csv']:
    path = DATA_DIR / filename
    with open(path, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            if row['gold'].lower() in fps_v1 or row['input'].lower() in fps_v1:
                print(f"Row {i}: gold='{row['gold']}', input='{row['input']}'")
