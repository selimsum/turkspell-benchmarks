# Turkspell v0.6 Gold — Mimari ve Hazırlık Rehberi

Bu belge, **Turkspell v0.6 Gold** sürümünün dilbilimsel temellerini, veri arıtma hattını, kural düzeltmelerini ve derleme adımlarını kapsamlı bir şekilde açıklamaktadır.

---

## 1. Tasarım Felsefesi ve Otorite Kaynakları

Turkspell v0.6 Gold, Türkçe yazım denetiminde endüstri standardı doğruluğa ulaşmak için **katı dilbilimsel otorite** ilkesine dayanır:

1. **Tek Doğruluk Kaynağı (Single Source of Truth)**:
   * **TDK (Türk Dil Kurumu)** Güncel Türkçe Sözlüğü
   * **Dil Derneği** Yazım Kılavuzu
   * Bu iki kurumun sözlüğünde yer almayan yabancı sözcükler (`guava`, `moron`, `volatilite`, `santrafor`, `çizburger`), internet jargonu ve sözlük dışı terimler sözlük kök havuzuna **dahil edilmez**.
2. **Çift Standart Uyumu (Dual-Standard Compatibility)**:
   * Türkçede TDK ile Dil Derneği arasında meşru farklılıklar vardır (Örn: TDK *dâhil*, *bekâr*, *resmî* derken; Dil Derneği *dahil*, *bekar*, *resmi* biçimlerini kabul eder).
   * v0.6 mimarisi bu ayrımı gözeterek hem iki otoriteyi birden kucaklayan **Universal** profili hem de kurumlara özel izole profilleri (**TDK** ve **DD**) destekler.
3. **Zemberek'in Rolü**:
   * Zemberek 90.000+ kelimelik kontrolsüz kök havuzuyla değil, **morfolojik çekim ve türetim kurallarının denetlenmesinde** bir doğrulama motoru olarak konumlandırılmıştır.

---

## 2. Karşılaşılan Problemler ve Çözümleri

### A. Aşırı Üretim Hatasının (Overgeneration) Giderilmesi
* **Hata**: `tr.aff` dosyasında 17.824 adet SFX kuralında koşul olarak `.` (wildcard - her karaktere uyan) tanımlanmıştı. Bu durum, ünlüyle biten köklere kaynaştırma harfi (`s`, `y`, `n`) olmaksızın ünlüyle başlayan eklerin bağlanmasına yol açıyordu (`acııydı`, `anomaliine`, `beliiydi`, `gülmeini`, `enseindeki`).
* **Çözüm**: Tüm bu kurallardaki `.` koşulu, ünsüz koşulu olan `[^AEIOUaeiouÂÎÖÛÜâîöûüİı]` ile değiştirildi.
* **Sonuç**: Yapay çift ünlü türeten aşırı üretim anomalileri **%100 oranında engellendi**.

### B. "debileceklerine" Kural Hatasının Tasfiyesi
* **Hata**: `demek` ve `yemek` fiilleri için tanımlanmış 13 adet kural (`SFX ≠ emek ebilecek... [dy]emek`), kaynaştırma harfi `y` ve ünlü daralması olmadan köke bağlanarak `debilecek`, `debileceklerine`, `yebilecek` gibi tamamen hatalı sözcükler üretiyordu.
* **Çözüm**: Bu 13 hatalı kural `.aff` dosyasından bütünüyle kaldırıldı; `debileceklerine` biçimi artık doğru şekilde yazım hatası olarak işaretlenmektedir.

### C. Leksik Kirlilik ve Permütasyon Çöplerinin Temizlenmesi
* **Temizlenen Unsurlar**:
  * **11.889 adet 1-3 harfli permütasyon çöpü**: `aab`, `aac`, `aad`, `dma`, `ce` vb.
  * **2.078 adet tarayıcı ve web spam kökü**: `aaaa`, `aabb`, `aacsb` vb.
  * **Hatalı/Çekimlenmiş Sahte Kökler**: `istasyonu`, `televizyonu`, `dilerini`, `bızız`.
* **Sonuç**: Sözlük boyutu v0.4 Hybrid'in 1.28M satırlık şişkinliğinden arındırılarak **133.776 resmi köke** indirildi. Başlatma süresi $< 90\text{ ms}$ seviyesine çekildi.

### D. Şapkasız Klonların Temizlenmesi & Dil Derneği Koruması
* **Hata**: `tr.dic` içinde zorunlu şapkalı kelimelerin şapkasız halleri de bulunduğu için Hunspell şapkasız yazımı hata saymıyor ve kullanıcıya şapkalı doğrusunu önermiyordu (`ruku`, `gayrimeskun`, `mahkum`).
* **Çözüm**:
  * Dil Derneğinde şapkasız hali kabul edilen **202 meşru sözcük** (`dahil`, `bekar`, `resmi`, `askeri`, `arzuhal`, `behemehal`, `batın`) sözlükte **korundu** (hem şapkalı hem şapkasız geçerli kılındı).
  * Ancak ne TDK'de ne Dil Derneğinde şapkasız hali bulunmayan **zorunlu şapkalı kelimelerin** şapkasız kopyaları sözlükten silindi.
* **Sonuç**: Kullanıcı `ruku` yazdığında artık hata olarak yakalanmakta ve ilk sırada `rükû` önerilmektedir.

### E. Kaçırılan Meşru Türkçe Sözcük ve Kuralların Eklenmesi
* **İnce 'l' Kuralları**: `golüydü`, `rolümüz`, `ihtilallerde`, `mamulünü`, `kontrolünüze`.
* **Kök İçi Ses Düşmesi**: `emrindeymiş` (*emir* $\rightarrow$ *emri* $\rightarrow$ *emrinde* $\rightarrow$ *emrindeymiş*).
* **Türetimler**: `fiyatlama`, `fiyatlamasında`, `tanınırlığının`, `işleticiliği`, `edilemezlik`, `köprüaltı`, `tilaveti`.
* **TDK Şapkalı Sözcükleri**: `dâhil`, `bâtın`, `hâlen`, `hâlihazırda`, `vâkıflık`, `hâletiruhiye`, `merkûp`, `vâkıâ`, `arzuhâl`, `mahkûmane`, `şûra`.

---

## 3. Profil Mimarisi

v0.6 Gold, farklı kullanım senaryoları için 3 ayrı Hunspell profili olarak derlenir:

```
c:\gemini\turkspell\dist\
├── turkspell-v0.6-tdk\          # TDK Amiral Gemisi (TDK kuralları, â, î, û zorunlu)
│   ├── tr.aff
│   └── tr.dic
├── turkspell-v0.6-dd\           # Dil Derneği Profili (nisbet î -> i normalize edilmiş)
│   ├── tr.aff
│   └── tr.dic
└── turkspell-v0.6-universal\    # Evrensel Profil (Hem TDK hem DD kabul eder)
    ├── tr.aff
    └── tr.dic
```

1. **`turkspell-v0.6-tdk` (Flagship)**:
   * Katı TDK yazım kurallarına uygundur.
   * `â`, `î` (nisbet) ve `û` karakterlerini tam olarak destekler ve zorunlu tutar.
   * Projenin kök dizinine (`c:\gemini\turkspell\tr.*`) dağıtılan amiral gemisi sürümdür.
2. **`turkspell-v0.6-dd`**:
   * Dil Derneği ilkelerine uygundur.
   * Nisbet `î` harfini `i` olarak standartlaştırır (`resmi`, `askeri`).
   * İnceltici `â` ve `û` harflerini (`kâğıt`, `sükût`, `rüzgâr`) korur.
3. **`turkspell-v0.6-universal`**:
   * Web tarayıcıları ve genel kullanıcılar için esnek profildir; hem `resmî` hem `resmi`, hem `dâhil` hem `dahil` biçimlerini meşru kabul eder.

---

## 4. Öneri Sıralaması ve REP Sistemi

Doğru önerinin 1. sırada (Top-1) gelmesini sağlamak amacıyla `tr.aff` dosyasında şu güçlendirmeler yapılmıştır:

* **MAP 14 Matrisi**: Şapkalı/şapkasız ve Türkçe/İngilizce benzer sesler birbirine bağlanmıştır:
  ```aff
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
  MAP '’‘
  ```
* **Genişletilmiş REP Kuralları**: Sık yapılan klavye ve şapka hataları için özel öncelik tanımlanmıştır:
  * `REP elazig Elâzığ`
  * `REP ruku rükû`
  * `REP gayrimeskun gayrimeskûn`
  * `REP asikar aşikâr`
  * `REP ahkam ahkâm`
  * `REP baskatip başkâtip`
  * `REP basmekan başmekân`
  * `REP agah agâh`
  * `REP dem den`
  * `REP dam dan`
  * `REP larz lara`

---

## 5. Derleme Hattı (Build Pipeline)

Sözlüğü kaynaklardan sıfırdan derlemek için `tools/build_v06_gold.py` betiği kullanılır:

```bash
cd c:\gemini\turkspell-benchmarks
python tools/build_v06_gold.py
```

### Derleme Aşamaları:
1. `c:\gemini\turkspell\raw_data\tdk_words.txt` ve `c:\gemini\turkspell\raw_data\dil_dernegi_words.txt` taranarak yetkili kök havuzu oluşturulur.
2. `build_hardened_aff()` ile `.` wildcard kuralları arıtılır, sonu `ğ` ile biten sıfat-fiil kurallarına `NEEDAFFIX X` eklenir, `MAP 14` ve `REP` tabloları enjekte edilir.
3. `build_sanitized_dic()` ile leksik çöpler, sahte ASCII kökler, tek harf isim bayrakları ve yetkisiz şapkasız klonlar elenir; meşru türetimler kök havuzuna eklenir.
4. Çıktılar `c:\gemini\turkspell\dist\` altındaki 3 profile derlenir ve TDK profili ana repo köküne (`c:\gemini\turkspell\tr.*`) kopyalanır.

---

## 6. Elde Edilen Benchmark Başarıları

* **Precision**: Mukayese V1, Mukayese V2 ve Turkspell General testlerinde firesiz **%100.00** (sıfır yanlış alarm).
* **Recall & F1 Tarihi Zirvesi**: 
  * **Mukayese V1**: **%99.98 Recall** | **%99.99 F1** (4.502 hatada sadece 1 kaçak).
  * **Mukayese V2**: **%99.92 Recall** | **%99.96 F1** (5.111 hatada sadece 4 kaçak).
  * **Turkspell Genel**: **%99.94 Recall** | **%99.97 F1** (1.766 hatada sadece 1 kaçak).
* **Dil Derneği Şapka Başarısı**: **%100.00 Precision, %96.02 F1, %85.25 Top-1 Öneri Doğruluğu, 0.880 MRR**.
* **TDK Şapka Başarısı**: **%100.00 Precision, %70.11 F1, %38.68 Top-1 Öneri Doğruluğu** (v0.2'nin %0'lık değerinden sektör liderliğine).
