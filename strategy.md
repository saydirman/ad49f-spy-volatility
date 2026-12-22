# AD49F | Önceden belirlenen test protokolü

10 bp tek yön maliyette 2020–2025 dinamik Sharpe eksi eşleşmiş sabit Sharpe pozitifse hipotez desteklenir. Bu, anlamlılık testi veya gelecek performans garantisi değildir. Sonuçlara göre kural değiştirilmeyecek.

Yalnızca etf_adj_close_matrix.csv içindeki date ve USD düzeltilmiş SPY, IEF kapanışları kullanılacak. Ek temettü yok. Tarihleri sırala, mükerrer tarih veya geçersiz, eksik, pozitif olmayan fiyat varsa bildir ve dur. Doldurma yok. 2004 ısınma, 2005–2019 geliştirme, 2020–2025 test. 2026 hariç.

Her pencere önceki yılın son kapanışında 10.000 USD nakitle başlar. CSV ay sonu kapanışı dahil 21 SPY fiyatından son 20 basit getirinin örneklem standart sapması × √252 = σ. SPY hedefi min(1, 0.10/σ), σ sıfırsa 1, kalan IEF. %10 model parametresidir. Yetersiz geçmişi kaydet ve sinyal verme. İlk sinyal önceki aralık sonunda. Sonraki işlem günü kapanışına dek eski payları değerle, sonra işlem yap. Kesirli paylar işlemler arasında sabit. Kaldıraç, kısa satış ve son kapanışta tasfiye yok.

SPY al-tut yalnız ilk kapanışta alır. %60 SPY ve eşleşmiş sabit portföyler dinamikle aynı tarihlerde aylık dengelenir. Eşleşmiş hedef yalnız geliştirme dönemi 10 bp dinamik stratejinin ilk yatırım kapanışı dahil günlük işlem sonrası SPY oranlarının aritmetik ortalamasıdır. Testin tüm maliyetlerinde aynıdır.

İlk alım dahil her iki yönde mutlak emir tutarı üzerinden 10 bp (5 komisyon + 5 kayma), testte ayrıca 0, 5, 25, 50 bp. Maliyet sonrası değer V = işlem öncesi değer − oran × Σ|hedef × V − mevcut değer| sayısal çözülür. Nakit bütçesini kontrol et.

İlk maliyet dahil günlük basit getiriler, sıfır risksiz oran, örneklem sapması ve √252 ile yıllık oynaklık ve Sharpe (sapma sıfırsa tanımsız). CAGR ve yıllık hacim için geçen gün/365,25. İlk alım hariç işlem günleri ve yıllık brüt hacim (mutlak emirler / işlem öncesi değer oranlarının toplamı / yıl). Son değer, toplam getiri, zirveye göre en derin düşüş, ortalama SPY ve toplam maliyet raporlanır.

Bağımsız oynaklık, işlem gecikmesi, geleceği değiştirme, maliyetsiz al-tut, bütçe ve geliştirme kalibrasyonu kontrol edilecek.
