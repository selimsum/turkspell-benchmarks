import os

query_words = ['kağıt', 'hakimevi', 'alim', 'sekil']
for root, dirs, files in os.walk('c:/gemini/turkspell'):
    for file in files:
        if file.endswith('.py'):
            path = os.path.join(root, file)
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    for i, line in enumerate(f, 1):
                        for qw in query_words:
                            if f'"{qw}"' in line or f"'{qw}'" in line or f'"{qw}/' in line:
                                print(f"{path}:{i} -> {line.strip()}")
            except Exception:
                pass
