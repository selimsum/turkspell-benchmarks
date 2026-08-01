import csv
import re
import math
import random
import numpy as np
import sys
import argparse
from tqdm import tqdm
import json
from pathlib import Path
from zemberek import TurkishMorphology

# Root of turkspell-benchmarks repo
BASE = Path(__file__).parent.parent
sys.path.append(str(BASE / 'spell-checking-and-correction'))

from data_preprocessing import DataProcessing

class CollisionFreeDataProcessing(DataProcessing):
    def __init__(self, morphology):
        super().__init__()
        self.morphology = morphology
        
    def corrupt_word_with_filter(self, word):
        # We try to corrupt the word so that the output is NOT a valid word
        # in the Turkish dictionary according to Zemberek morphology analysis.
        for attempt in range(100):
            corrupted = self.corrupt_word(word)
            if corrupted == word:
                continue
            # Check if Zemberek parses this as a valid word
            parses = list(self.morphology.analyze(corrupted))
            if not parses:
                # Valid non-word typo found!
                return corrupted
        # Fallback to the last corrupted form if we hit the limit (highly unlikely to happen 100 times)
        return corrupted

def is_incorrect_colloquial_word(word):
    w = word.strip().lower()
    # 1. Colloquial compound verb merges
    for prefix in ['farket', 'farked', 'terket', 'terked', 'yokol', 'varol', 'sağol']:
        if w.startswith(prefix):
            return True
            
    # 2. Lowercase abbreviations/acronyms (should be capitalized with apostrophes)
    for acronym in ['cd', 'kdv', 'tbmm', 'tc', 'tl']:
        if w == acronym or w.startswith(acronym + 'ler') or w.startswith(acronym + 'nin') or w.startswith(acronym + 'ye') or w.startswith(acronym + 'yi') or w.startswith(acronym + 'de'):
            return True
    if w.startswith('cd') or w.startswith('kdv'):
        return True
        
    # 3. Incorrect plural harmony on loanwords
    if 'kanaatlar' in w:
        return True
        
    # 4. Informal phonetic spellings of verbs
    for slang in ['yollucam', 'yapcam', 'gitcem', 'gelcem', 'gidiyom', 'geliyom']:
        if slang in w:
            return True
            
    return False

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config-file", type=str, default=str(BASE / "spell-checking-and-correction" / "processing_conf_v3.json"))
    args = parser.parse_args()

    print("Initializing Zemberek Morphological Analyzer...")
    morphology = TurkishMorphology.create_with_defaults()

    with open(args.config_file, encoding='utf-8') as json_data_file:
        data = json.load(json_data_file)

    word_distribution = data["out_dist"]
    input_filenames = data["input_files"]
    input_dist = data["input_dist"]

    input_num = (data["out_dist"]["corrupted"] + data["out_dist"]["non_corrupted"]) * data["out_num"]
    
    print(f"Loading input words (target count: {input_num})...")
    words = []
    for i, name in enumerate(input_filenames):
        full_path = BASE / name
        with open(full_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        # Filter out incorrect colloquial merges/acronyms before sampling
        filtered_lines = [word.rstrip() for word in lines if not is_incorrect_colloquial_word(word)]
        w = random.choices(filtered_lines, k=int(input_dist[i] * input_num))
        words.extend(w)

    processor = CollisionFreeDataProcessing(morphology)
    out_size = data["out_num"]

    foreign_filename = data["foreign_file"]
    if foreign_filename is not None and foreign_filename != "":
        full_foreign_path = BASE / foreign_filename
        processor.import_foreign_words(str(full_foreign_path))

    # Identify indices
    ids = np.arange(len(words))
    corrupted_ids = np.random.choice(ids, int(out_size * word_distribution['corrupted']), replace=False)
    non_corrupted_ids = np.random.choice(ids, int(out_size * word_distribution['non_corrupted']), replace=False)

    print("Preparing corrupted words (with collision filtering)...")
    corrupted_words = []
    for i in tqdm(corrupted_ids):
        corrupted_words.append(processor.corrupt_word_with_filter(words[i]))

    # Produce random words
    print("Preparing random words...")
    random_words = []
    for _ in tqdm(range(int(out_size * word_distribution['random']))):
        random_words.append(processor.random_word())

    # Produce random foreign words
    random_foreign_words = []
    if foreign_filename is not None and foreign_filename != "":
        print("Preparing foreign words...")
        for _ in tqdm(range(int(out_size * word_distribution['foreign_random']))):
            random_foreign_words.append(processor.random_foreign_word())

    # Write created words to file
    out_path = BASE / data["out_file"]
    print(f"Writing dataset to {out_path}...")
    
    # Ensure parent directory exists
    out_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(out_path, "w", encoding="utf-8") as out_file:
        out_file.write('gold,input\n')

        for i, id_val in enumerate(corrupted_ids):
            out_file.write(words[id_val] + ',' + corrupted_words[i] + '\n')

        for id_val in non_corrupted_ids:
            out_file.write(words[id_val] + ',' + words[id_val] + '\n')

        for word in random_foreign_words:
            out_file.write(',' + word + '\n')

        for word in random_words:
            out_file.write(',' + word + '\n')
            
    print("Generation complete!")

if __name__ == "__main__":
    main()
