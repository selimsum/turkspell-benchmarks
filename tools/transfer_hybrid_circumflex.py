import os
import shutil
import re
from pathlib import Path

TURKSPELL_DIR = Path(r"c:\gemini\turkspell")
AFF_PATH = TURKSPELL_DIR / "tr.aff"
DIC_PATH = TURKSPELL_DIR / "tr.dic"

# Mandatory circumflex words that must ONLY exist with circumflex in tr.dic
# (The dehatted duplicates must be removed so that Hunspell flags unhatted forms as typos and suggests the hatted forms)
MANDATORY_HATTED_WORDS = {
    "sükût": "sükut",
    "mahkûm": "mahkum",
    "mefkûre": "mefkure",
    "rükû": "rüku",
    "sükûn": "sükun",
    "sükûnet": "sükunet",
    "sükûnetli": "sükunetli",
    "sükûnetle": "sükunetle",
    "sükûti": "sükuti",
    "yekûn": "yekun",
    "kâin": "kain",
    "kûfi": "kufi",
    "meskûn": "meskun",
    "meşkûr": "meşkur",
    "harcıâlem": "harcıalem",
    "eflâni": "eflani",
    "celâli": "celali",
    "bâtıniye": "batıniye",
    "âdemcilik": "ademcilik",
    "mâniasız": "maniasız",
    "mahkûmane": "mahkumane",
    "mahkûk": "mahkuk",
    "mahkûmiyet": "mahkumiyet",
    "hilalî": "hilali",
    "muhammedî": "muhammedi",
    "misakımillî": "misakımilli"
}

def transfer_circumflex():
    print("=== TRANSFERRING HYBRID CIRCUMFLEX LOGIC TO MAIN TURKSPELL ===")
    
    # Backup
    if not (TURKSPELL_DIR / "tr.aff.orig").exists():
        shutil.copy2(AFF_PATH, TURKSPELL_DIR / "tr.aff.orig")
        print("Backed up tr.aff to tr.aff.orig")
    if not (TURKSPELL_DIR / "tr.dic.orig").exists():
        shutil.copy2(DIC_PATH, TURKSPELL_DIR / "tr.dic.orig")
        print("Backed up tr.dic to tr.dic.orig")
        
    # 1. Update tr.dic: Remove unhatted duplicates for mandatory circumflex words
    words_to_remove = set(MANDATORY_HATTED_WORDS.values())
    print(f"Purging {len(words_to_remove)} unhatted duplicate roots from tr.dic...")
    
    with open(DIC_PATH, "r", encoding="utf-8") as f:
        header = f.readline().strip()
        lines = f.readlines()
        
    new_lines = []
    removed_count = 0
    for line in lines:
        head = line.strip().split("/")[0]
        if head in words_to_remove:
            removed_count += 1
            continue
        new_lines.append(line)
        
    new_header = str(len(new_lines)) + "\n"
    with open(DIC_PATH, "w", encoding="utf-8") as f:
        f.write(new_header)
        f.writelines(new_lines)
    print(f"Updated tr.dic: removed {removed_count} unhatted duplicate entries. New total: {len(new_lines)}")
    
    # 2. Update tr.aff: Enhanced MAP and REP rules from Hybrid
    with open(AFF_PATH, "r", encoding="utf-8") as f:
        aff_content = f.read()
        
    # Enhanced MAP lines
    old_map = """MAP 11
MAP aâAÂ
MAP uûüUÛÜ
MAP iîıİÎI
MAP oöOÖ
MAP eêEÊ
MAP cçCÇ
MAP gğGĞ
MAP sşSŞ
MAP vwyVWY
MAP qkQK
MAP '’‘"""

    new_map = """MAP 14
MAP aâAÂ
MAP uûUÛ
MAP uüUÜ
MAP iîİÎ
MAP ıiIİ
MAP oöOÖ
MAP eêEÊ
MAP cçCÇ
MAP gğGĞ
MAP sşSŞ
MAP ddtDDT
MAP bbpBBP
MAP vwyVWY
MAP '’‘"""

    if old_map in aff_content:
        aff_content = aff_content.replace(old_map, new_map)
        print("Successfully updated MAP rules in tr.aff")
    else:
        print("Notice: Existing MAP block differed; applying regex update.")
        aff_content = re.sub(r'MAP \d+\n(?:MAP [^\n]+\n)+', new_map + '\n', aff_content, count=1)
        
    # Additional REP rules for circumflex corrections
    rep_rules = [
        "REP sükut sükût",
        "REP mahkum mahkûm",
        "REP mefkure mefkûre",
        "REP rüku rükû",
        "REP sükun sükûn",
        "REP sükunet sükûnet",
        "REP sükunetli sükûnetli",
        "REP sükunetle sükûnetle",
        "REP sükuti sükûti",
        "REP yekun yekûn",
        "REP kain kâin",
        "REP kufi kûfi",
        "REP meskun meskûn",
        "REP meşkur meşkûr",
        "REP celali celâli",
        "REP eflani eflâni",
        "REP batıniye bâtıniye",
        "REP ademcilik âdemcilik",
        "REP maniasız mâniasız",
        "REP harcıalem harcıâlem",
        "REP mahkumane mahkûmane",
        "REP mahkuk mahkûk",
        "REP mahkumiyet mahkûmiyet",
        "REP hilali hilalî",
        "REP muhammedi muhammedî",
        "REP misakımilli misakımillî",
        "REP temsilî temsili",
        "REP habeşî habeşi",
        "REP mirî miri",
        "REP ilahî ilahi"
    ]
    
    # Find REP count line and update
    m = re.search(r'REP (\d+)', aff_content)
    if m:
        current_rep_count = int(m.group(1))
        new_rep_count = current_rep_count + len(rep_rules)
        aff_content = aff_content[:m.start()] + f"REP {new_rep_count}\n" + "\n".join(rep_rules) + "\n" + aff_content[m.end()+1:]
        print(f"Added {len(rep_rules)} REP rules to tr.aff (Total REP: {new_rep_count})")
        
    with open(AFF_PATH, "w", encoding="utf-8") as f:
        f.write(aff_content)
    print("tr.aff updated successfully.")
    print("Hybrid circumflex logic transfer completed!")

if __name__ == "__main__":
    transfer_circumflex()
