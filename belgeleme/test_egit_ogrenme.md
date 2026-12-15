# test_egit_ogrenme.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_egit_ogrenme.py`
- **Açıklama:** test_egit_ogrenme.py — Eğitim sürecinin öğrenmenin gerçekliğini test eder.

Sorulara cevap arar:
  1. Eğitilmiş model, eğitilmemiş (sıfır) modelden daha iyi mi?
  2. Daha fazla eğitim verisi, daha düşük hold-out hatası mı verir? (öğrenme eğrisi)
  3. Tahminler ground truth ile korelasyonlu mu?
  4. Overfitting var mı? (eğitim hatası vs hold-out hatası)
  5. Hold-out isimleri eğitimde gerçekten görülmemiş mi?

Çalıştırma: python3 test_egit_ogrenme.py

## Fonksiyonlar (Functions)

### kontrol()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### pearson()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_egitilmis_daha_iyidir()

**Ne işe yarar:** Eğitilmiş Damak modeli, sıfırdan başlatılmış modelden hold-out'ta
düşük MAE ile daha iyi tahmin yapmalıdır.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_ogrenme_egrisi()

**Ne işe yarar:** Artan eğitim büyüklüğüyle hold-out MAE'nin düşmesi beklenir
(monotonik zorunlu değil ama genel eğilim downward olmalı).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_tahmin_korelasyonu()

**Ne işe yarar:** Modelin tahminleri, ground truth ödüllerle pozitif korelasyonlu olmalı.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_overfitting_yok()

**Ne işe yarar:** Hold-out hatası, eğitim hatasıyla kıyaslanabilir olmalı;
çok büyük bir fosil boşluk overfitting'i işaret eder.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_holdout_gercekten_gorulmemis()

**Ne işe yarar:** Hold-out isimleri eğitim kümesinde hiç geçmemeli.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_sinif_siralamasi()

**Ne işe yarar:** Modelin kategori bazlı ortalama tahminleri, gerçek sırayla
uyumlu olmalı (relative ordering).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_secim_isabet()

**Ne işe yarar:** Modelin en yüksek tahmini kullandığında, gerçekte en yüksek
ödülü veren seçenekleri seçme oranı yüksek olmalı.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
