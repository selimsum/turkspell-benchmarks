import re
from collections import Counter

with open("turkspell_drops_report.txt", "r", encoding="utf-8") as f:
    text = f.read()

sections = text.split("================================================================================")
print(f"Total sections: {len(sections)}")

for sec in sections:
    lines = sec.strip().splitlines()
    if not lines:
        continue
    print("\n--------------------------------------------------")
    print(lines[0]) # Section title or header
    
    # Extract recall drops (False Negatives: misspelled words not flagged)
    fn_matches = re.findall(r"Input:\s*'([^']+)'\s*\|\s*Expected \(Gold\):\s*'([^']*)'", sec)
    
    # If in Recall Drops sub-section
    fn_section = ""
    if "Recall (%) Drops" in sec:
        fn_part = sec.split("Recall (%) Drops")[1].split("F1 (%) Drops")[0]
        fn_drops = re.findall(r"Input:\s*'([^']+)'\s*\|\s*Expected \(Gold\):\s*'([^']*)'", fn_part)
        print(f"False Negatives (Recall drops): {len(fn_drops)}")
        
        # Categorize fn_drops
        categories = Counter()
        for inp, gold in fn_drops:
            # Check circumflex / hat accent issue: e.g. adem -> âdem, hakim -> hâkim, edebi -> edebî, vs.
            # Strip circumflex from gold and check if it matches inp
            unhat_gold = gold.replace('â','a').replace('Â','A').replace('î','i').replace('Î','İ').replace('û','u').replace('Û','U').replace('ê','e').replace('Ê','E')
            if unhat_gold.lower() == inp.lower():
                categories['Circumflex / Düzeltme İşareti (â,î,û missing in input)'] += 1
            elif any(c.isdigit() for c in inp):
                categories['OCR / Typo with numbers inserted (e.g. 5abağınızın, 6oktan, c4hennem)'] += 1
            elif any(c in 'qwxy' for c in inp.lower()):
                categories['Foreign letters / English input'] += 1
            elif inp.lower() == gold.lower():
                categories['Casing / Capitalization difference only'] += 1
            else:
                categories['Other typos / Morphological unflagged'] += 1
        
        for cat, cnt in categories.most_common():
            print(f"  - {cat}: {cnt}")
            
    if "Correction Accuracy (%) Drops" in sec:
        corr_part = sec.split("Correction Accuracy (%) Drops")[1]
        corr_drops = re.findall(r"Input:\s*'([^']+)'\s*\|\s*Expected \(Gold\):\s*'([^']*)'\s*\|\s*Suggestions Returned:\s*\[(.*?)\]", corr_part)
        print(f"Failed Corrections (Correction drops): {len(corr_drops)}")
        
        corr_cats = Counter()
        for inp, gold, sugs in corr_drops:
            unhat_gold = gold.replace('â','a').replace('Â','A').replace('î','i').replace('Î','İ').replace('û','u').replace('Û','U').replace('ê','e').replace('Ê','E')
            if gold == '':
                corr_cats['Foreign/Non-Turkish gold empty (English/Garbage)'] += 1
            elif unhat_gold.lower() == inp.lower():
                corr_cats['Circumflex missing in input, suggestion failed'] += 1
            elif sugs == "None" or sugs == "":
                corr_cats['No suggestions returned (None)'] += 1
            elif any(c.isdigit() for c in inp):
                corr_cats['Typo with digits (OCR/leetspeak)'] += 1
            elif inp.isupper() or gold.isupper():
                corr_cats['All Caps / Uppercase casing issue'] += 1
            else:
                corr_cats['Other suggestion failure (Gold not top-1)'] += 1
                
        for cat, cnt in corr_cats.most_common():
            print(f"  - {cat}: {cnt}")
