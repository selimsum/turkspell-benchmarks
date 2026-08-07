import os

query = "alim"
for root, dirs, files in os.walk('c:/gemini/turkspell'):
    for file in files:
        if file.endswith(('.json', '.txt', '.csv', '.py', '.md')):
            path = os.path.join(root, file)
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    for i, line in enumerate(f, 1):
                        if 'alim' in line.lower():
                            if '"alim"' in line.lower() or 'alim/' in line.lower() or line.strip() == 'alim':
                                print(f"{path}:{i} -> {line.strip()}")
            except Exception:
                pass
