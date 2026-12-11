import sys, os, csv, unicodedata
from pathlib import Path

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).parent.parent
DATA_DIR = BASE / 'data' / 'active'

# Words with missing circumflex (add hats)
CIRCUMFLEX_MAP = {
    'harekatından': 'harekâtından',
    'güzergaha': 'güzergâha',
    'eşkalinden': 'eşkâlinden',
    'sükunette': 'sükûnette',
    'sahtekara': 'sahtekâra',
    'sahtekarla': 'sahtekârla',
    'fedakarlığın': 'fedakârlığın',
    'hakimiyetleriyle': 'hâkimiyetleriyle',
    'mahkumiyetlerden': 'mahkûmiyetlerden',
    'tövbekarlar': 'tövbekârlar',
    'istimlakten': 'istimlâkten',
}

# Outdated or non-standard single-word spellings -> Modern TDK standard
OUTDATED_MAP = {
    'dinazorlarla': 'dinozorlarla',
    'entellektüellik': 'entelektüellik',
    'laboratuarların': 'laboratuvarların',
    'konservatuarların': 'konservatuvarların',
    'meyvaların': 'meyvelerin',
    'müşahadesine': 'müşahedesine',
    'mşahadesine': 'müşahedesine',
    'klavuza': 'kılavuza',
    'eşkiyalığa': 'eşkıyalığa',
    'dışardaysa': 'dışarıdaysa',
    'hapisanelerin': 'hapishanelerin',
    'dökümanını': 'dokümanını',
    'küsüratını': 'küsuratını',
    'flarmoni': 'filarmoni',
    'düzenlicem': 'düzenleyeceğim',
    'edilememezlik': 'edilemezlik',
    'kanapeye': 'kanapeye', # valid
}

# Invalid merged compounds / multi-word verb concatenations to remove from single-word spellchecker dataset
MERGED_COMPOUNDS_TO_REMOVE = {
    'arzedecek', 'arzetmediği', 'sevkedeceği', 'sevkedildiğini', 'sevkedileceği', 'sevkedilen',
    'başedemiyorum', 'başet', 'andiçmemesi', 'sözediyorsunuz', 'hoşgörmesi', 'içiçeydi',
    'yanyanayken', 'tuzukuru', 'ondokuzu', 'değiştokuşu', 'sefertas', 'evsahipliğinde',
    'aslolarak', 'hindistanceviz', 'kurtbağr', 'yolağz', 'çamsakız', 'teşkilatıesasiye'
}

def clean_file(filename):
    path = DATA_DIR / filename
    if not path.exists():
        return
        
    rows = []
    with open(path, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)
            
    cleaned_rows = []
    removed_count = 0
    fixed_count = 0
    
    for r in rows:
        gold = r['gold'].strip()
        inp = r['input'].strip()
        
        # Check if merged compound to remove
        if gold.lower() in MERGED_COMPOUNDS_TO_REMOVE or inp.lower() in MERGED_COMPOUNDS_TO_REMOVE:
            removed_count += 1
            continue
            
        fixed = False
        gold_lower = gold.lower()
        inp_lower = inp.lower()
        
        # Fix circumflex
        if gold_lower in CIRCUMFLEX_MAP:
            gold = CIRCUMFLEX_MAP[gold_lower]
            if inp_lower == gold_lower:
                inp = gold
            fixed = True
            
        # Fix outdated spelling
        if gold_lower in OUTDATED_MAP:
            gold = OUTDATED_MAP[gold_lower]
            if inp_lower == gold_lower:
                inp = gold
            fixed = True
            
        if fixed:
            fixed_count += 1
            
        cleaned_rows.append({'gold': gold, 'input': inp})
        
    print(f"File {filename}: {len(rows)} initial rows -> {len(cleaned_rows)} cleaned rows ({removed_count} removed, {fixed_count} fixed)")
    
    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['gold', 'input'])
        writer.writeheader()
        writer.writerows(cleaned_rows)

if __name__ == "__main__":
    clean_file('mukayese_v1_clean.csv')
    clean_file('mukayese_v2_clean.csv')
