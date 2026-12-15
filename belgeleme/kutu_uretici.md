# kutu_uretici.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/kutu_uretici.py`
- **Açıklama:** Kutu üretici — gizli kural dünyası.

<govde>_emr isimli dosyalar üretir; içerik ödülü kurallar motorundan gelir.
Organizma kuralı GÖRMEZ; sadece (isim, ödül) örneklerinden çıkarır.

  python3 kutu_uretici.py            # kutuyu üret (kurallar.json)
  python3 kutu_uretici.py --temizle  # kutuyu sil

egit.py de aynı motoru import eder (ground truth = bu dosya).

## Fonksiyonlar (Functions)

### load_cfg()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit, main, test_egit_ogrenme

### features()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit, main, test_egit_ogrenme

### _eslesir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit, main, test_egit_ogrenme

### odul_hesapla()

**Ne işe yarar:** İsim → ödül: sıralı kurallar, ilk eşleşen; yoksa varsayılan.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit, main, test_egit_ogrenme

### derinlik_bul()

**Ne işe yarar:** 'kutular/k02/ax/dosya_emr' → derinlik 2 (klasör katmanı).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit, main, test_egit_ogrenme

### kutu_tam_deger()

**Ne işe yarar:** Kutunun GERÇEK değeri (laboratuvar hesabı — organizma görmez):
isim kuralı ödülü × (1 + derinlik).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit, main, test_egit_ogrenme

### _govde()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit, main, test_egit_ogrenme

### icerik_yaz()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit, main, test_egit_ogrenme

### kutu_uret()

**Ne işe yarar:** 20 kutu (dosya) — rastgele derinliklerde klasörlerde.

Değer = isim kuralı ödülü × (1 + derinlik): derin klasör = büyük ödül.
Eski 5000'lik tek-kutu dünyası da temizlenir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit, main, test_egit_ogrenme
