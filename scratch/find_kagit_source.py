import os

query = "kağıt"
for root, dirs, files in os.walk('c:/gemini/turkspell'):
    for file in files:
        if file.endswith(('.json', '.txt', '.csv', '.py', '.dic')):
            path = os.path.join(root, file)
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    for i, line in enumerate(f, 1):
                        l_strip = line.strip()
                        if 'kağıt/' in line or l_strip == 'kağıt' or '"kağıt"' in line:
                            print(f"{path}:{i} -> {l_strip}")
            except Exception:
                pass
