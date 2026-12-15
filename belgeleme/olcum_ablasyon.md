# olcum_ablasyon.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/olcum_ablasyon.py`
- **Açıklama:** std_taban taraması + sensör ablasyonu  (olcum_sezgi.py ile aynı klasörde çalışır).

Protokol (hepsi tek koşuda, aynı veri, aynı prequential geçiş):
  * Tek kronolojik geçiş; hafıza t-bosluk'a kadarını bilir.  Değerlendirme yalnızca SAHNE sezgisi
    (HamKNN atlanır -> hızlı).  Ölçü: komut-içi (tabakalı) AUC, ödüllü vs nötr.
  * DEV = ilk %bolum satır (ayar/seçim burada), TEST = son satırlar (yalnızca seçilen yapılandırma).
  * Ablasyon: bir sensör boyutu tüm satırlarda 0'a sabitlenir -> z de Δ de sıfırlanır.
    fark = AUC(tam) - AUC(varyant), aynı satırlarda; >0 ise o boyut İŞE YARIYOR.
  * Güven aralığı: ardışık BLOKLARla bootstrap (ödül öbekleri otokorelasyonlu).
  * Tek-boyut ablasyonu YEDEKLİ sensörleri gizler (biri çıkınca diğeri telafi eder): bu yüzden
    --grup ile hem 'KALDIR' hem 'YALNIZ' (yalnızca o grup kalsın) varyantı da koşturulur.
  * Çoklu karşılaştırma: ~22 boyut -> %95 aralıkta ~1 yanlış pozitif beklenir; '*' kesin kanıt değil.

  python olcum_ablasyon.py --bosluk 100
  python olcum_ablasyon.py --taban 0.001,0.01,0.02,0.05 --grup "enerji=0,1;ag=5,6,7"

## Fonksiyonlar (Functions)

### auc_hizli()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### tabakali()

**Ne işe yarar:** Komut-içi AUC (poz×neg çift sayısıyla ağırlıklı). None değerli satırlar atlanır.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### blok_fark()

**Ne işe yarar:** AUC(a) - AUC(b), ortak kapsam satırlarında, blok bootstrap %95 aralığı.
Bloklar tik zamanında ardışık satir_idx dilimleridir; kapsam süzgeci sonra uygulanır
(ödül öbeklerinin zaman uzunluğu korunur).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _yamali_init()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### taban_ayarla()

**Ne işe yarar:** std_taban kurucuda atanan INSTANCE özniteliğidir; sınıfa atamak etkisiz. Kurucu TEK
seviye yamalanır (ayar _TABAN'dan okunur) -> tekrar çağrıldığında yamalar iç içe birikmez.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### taban_birak()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### normalizerlar()

**Ne işe yarar:** Takipçinin içindeki WelfordNormalizer örneklerini bulur (etkin std_taban'ı denetlemek için).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### etkin_taban()

**Ne işe yarar:** Yama (varsa) altında yeni bir takipçi kur, ilk satırı işle, içindeki std_taban değerlerini döndür.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### sahneler_uret()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### gecis()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### kos()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### kapsam()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
