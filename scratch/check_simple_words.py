import io
import sys
import subprocess

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

test_words = ['kapı', 'kapıyı', 'kilit', 'kilitleri', 'market', 'marketlerde', 'çorba', 'çorbalarımızı']

p = subprocess.Popen(['hunspell', '-d', 'c:/gemini/turkspell/tr', '-m'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
out, _ = p.communicate('\n'.join(test_words))

print(out)
