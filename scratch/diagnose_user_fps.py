import io
import sys
import subprocess
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

words = [
    "adanmışlığa", "adlandırılırken", "afişlet", "analitiğine", "ananelerimiz", "angajmandan",
    "aracılarımız", "arkticte", "ayırımlarından", "ayırana", "azalmıyorsa", "açardım",
    "açınızı", "aşamadaki", "barıştırırken", "basamaklı", "basılanlar", "belirlenirken",
    "benzetmemek", "beslenmelerin", "beyanınızda", "beğenmekle", "bitirirler", "boyatılmış",
    "budamaları", "bulabileceğiz", "bunalımda", "burkmaya", "büyülemeye", "bırakışım",
    "dalavereden", "damarımıza", "davranmamalısınız", "dermanını", "dinlenildiğimi",
    "düşürülemedi", "edasıdır", "ekosistemlerin", "erişilerek", "etkilememektedir",
    "etkisel", "etmemelerini", "etmeseydiler", "eğlencelerinden", "faturalarımızın", "fitler",
    "formumca", "gecikmemi", "gençlerdir", "gerekçelendirmesi", "gerçekleştirmemize",
    "geçemediğinin", "geçirebilmek", "geçmeyenlerden", "giremeyeceğin", "gurbetinde",
    "gururlanıyorum", "güfteyle", "gülümsemeleri", "güncelleyebiliyorlar", "güçsüzleşmesiyle",
    "haklarınızla", "harmancıyı", "hassanın", "hayatiyetine", "hayıflanacak", "hedeflendiğinde",
    "hoşlanmıyorsak", "hoşlanmıştır", "ihracatlarının", "iletebilirsiniz", "imzalamayacağına",
    "irticadır", "istismarcıların", "işittiğimizde", "kabuğumuza", "kakacaklardı", "kakışırken",
    "kaldırılabilsin", "kalkabilmeleri", "kapıyı", "karışımız", "kataloglarının", "kefenini",
    "kilitleri", "komplolardır", "kullanamamaktadır", "kuponun", "kurutulmakta", "kusturuncaya",
    "küçüleceğinden", "küçümsemememiz", "lazımlıkta", "lağvedilecek", "losyonlarının",
    "marketimi", "marketlerde", "mağduriyetini", "mekikli", "menteşelerindeki", "mevzilerimden",
    "meylediyordu", "meyvelerimizin", "miniklerimize", "mitinginin", "namlulu", "nitelendirenlere",
    "oturabilmek", "pasajında", "periyotta", "planlarımızda", "poşetli", "primde",
    "programınızdan", "protokolleri", "sabrediyorsun", "safhalarında", "sanayicilerin",
    "sataştığı", "savcılarının", "sevdiremedik", "seyircim", "seyirciydim", "sindiremeyenlere",
    "sokabildiğimiz", "sorduklarına", "sponsorlar", "söylemelisiniz", "söylemesini",
    "söylenmesine", "süitin", "sütünüzden", "sığdıramam", "tablosunun", "tartışılıyorken",
    "tedbirci", "tekrarlandı", "tembihlerde", "temsilin", "tenekede", "tilen", "tutmuyorsa",
    "tüzüğe", "tırmanmıştır", "ulaştır", "utanmakla", "uyutulmasını", "uyutulur", "uçularak",
    "uğrattıkları", "voleybolunda", "yakalayabilirdim", "yaklaşımlar", "yaşlanacak",
    "yitirilmesi", "yormayalım", "yönetmeliğini", "yönlendirdiklerine", "yükselteceğine",
    "zayıflatılmasıyla", "zehirliyormuş", "zincirini", "çaldığınızda", "çekilişleriyle",
    "çizebiliyorlar", "çorbalarımızı", "çıkartsanız", "özelikler", "öğrenmeliler",
    "ücretlendirme", "ülserinin", "ürettirdiğini", "ürküteceksin", "şehirlerine"
]

print(f"Total input words to test: {len(words)}")

p = subprocess.Popen(['hunspell', '-d', 'c:/gemini/turkspell/tr', '-l'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
out, _ = p.communicate('\n'.join(words))

flagged = set(out.splitlines())
print(f"Flagged as misspelled by current Turkspell: {len(flagged)} out of {len(words)}")

for w in sorted(list(flagged)):
    print(f"  - {w}")
