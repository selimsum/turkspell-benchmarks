import sys
import io
import re
from collections import Counter, defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def analyze_report(filename):
    with open(filename, 'r', encoding='utf-8') as f:
        text = f.read()

    sections = text.split("================================================================================")
    
    for idx, sec in enumerate(sections):
        if not sec.strip():
            continue
        print(f"\n================================================================================")
        title_match = re.search(r"TEST SET:\s*(.*)", sec)
        if title_match:
            print(f"TEST SET: {title_match.group(1)}")
        else:
            print(f"SECTION {idx}")

        # 1. False Negatives (Recall Drops)
        fn_part = re.search(r"--- Error Detection Recall.*?---\n(.*?)(?=\n---|\Z)", sec, re.DOTALL)
        if fn_part:
            fn_text = fn_part.group(1)
            fn_matches = re.findall(r"Input:\s*'([^']+)'\s*\|\s*Expected \(Gold\):\s*'([^']*)'", fn_text)
            print(f"\n--- RECALL DROPS / FALSE NEGATIVES ({len(fn_matches)} items) ---")
            
            fn_cats = defaultdict(list)
            for inp, gold in fn_matches:
                unhat_gold = gold.replace('â','a').replace('Â','A').replace('î','i').replace('Î','İ').replace('û','u').replace('Û','U').replace('ê','e').replace('Ê','E')
                
                # Check categories
                if unhat_gold.lower() == inp.lower():
                    fn_cats['Circumflex Omission (e.g. adem -> âdem, milli -> millî)'].append((inp, gold))
                elif any(c.isdigit() for c in inp):
                    fn_cats['Digit / OCR Typos (e.g. 5abağınızın, 6oktan, c4hennem)'].append((inp, gold))
                elif any(c in 'qwxy' for c in inp.lower()):
                    fn_cats['Foreign / Non-Turkish Inputs (e.g. aq7ascope, Computer, Total)'].append((inp, gold))
                elif inp.lower() == gold.lower():
                    fn_cats['Case / Capitalization mismatch'].append((inp, gold))
                else:
                    # Check letter substitution / omission
                    fn_cats['Unflagged Misspellings / Valid Morphological Over-generation'].append((inp, gold))
            
            for cat_name, items in fn_cats.items():
                print(f"\n  [{cat_name}] Count: {len(items)}")
                for inp, gold in items[:8]: # sample 8
                    print(f"    - '{inp}' -> '{gold}'")
                if len(items) > 8:
                    print(f"    ... and {len(items)-8} more")

        # 2. Failed Corrections
        corr_part = re.search(r"--- Error Correction Accuracy.*?---\n(.*?)(?=\n---|\Z)", sec, re.DOTALL)
        if corr_part:
            corr_text = corr_part.group(1)
            corr_matches = re.findall(r"Input:\s*'([^']+)'\s*\|\s*Expected \(Gold\):\s*'([^']*)'\s*\|\s*Suggestions Returned:\s*\[(.*?)\]", corr_text)
            print(f"\n--- CORRECTION DROPS / FAILED SUGGESTIONS ({len(corr_matches)} items) ---")
            
            corr_cats = defaultdict(list)
            for inp, gold, sugs_str in corr_matches:
                unhat_gold = gold.replace('â','a').replace('Â','A').replace('î','i').replace('Î','İ').replace('û','u').replace('Û','U').replace('ê','e').replace('Ê','E')
                sugs = [s.strip() for s in sugs_str.split(',') if s.strip()] if sugs_str != "None" and sugs_str != "" else []
                
                if gold == '':
                    corr_cats['Gold is Empty (Non-Turkish / Noise input where no suggestion expected)'].append((inp, gold, sugs))
                elif unhat_gold.lower() == inp.lower() and sugs_str == "None":
                    corr_cats['Circumflex missing in input & No suggestion returned'].append((inp, gold, sugs))
                elif unhat_gold.lower() == inp.lower() and sugs:
                    corr_cats['Circumflex missing in input & Gold suggestion returned at rank > 1'].append((inp, gold, sugs))
                elif sugs_str == "None" or not sugs:
                    corr_cats['No suggestions returned at all (None / Empty)'].append((inp, gold, sugs))
                elif any(c.isdigit() for c in inp):
                    corr_cats['Digit / Leetspeak Typos suggestion failure'].append((inp, gold, sugs))
                elif inp.isupper() or gold.isupper():
                    corr_cats['All-caps / Casing suggestion ranking issue'].append((inp, gold, sugs))
                else:
                    corr_cats['Typo suggestion ranking issue (Gold in suggestions but not #1, or wrong word #1)'].append((inp, gold, sugs))
                    
            for cat_name, items in corr_cats.items():
                print(f"\n  [{cat_name}] Count: {len(items)}")
                for inp, gold, sugs in items[:8]:
                    print(f"    - Input: '{inp}' | Gold: '{gold}' | Suggestions: {sugs}")
                if len(items) > 8:
                    print(f"    ... and {len(items)-8} more")

if __name__ == '__main__':
    analyze_report("turkspell_drops_report.txt")
