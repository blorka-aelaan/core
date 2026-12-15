# paket.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/paket.py`
- **Açıklama:** paket.py — Debian beyini: "bu dosya ne, ne işe yarar?"

Kaynak: dpkg'ın KENDİ veritabanı (dış etiket yok — Debian zaten
kendini etiketlemiş):

    /var/lib/dpkg/status       → paket → bölüm, açıklama, öncelik
    /var/lib/dpkg/info/*.list  → paket → sahip olduğu dosyalar

İki organ:

  1) BİLGİ TABANI (sorgulanabilir, kesin): `/usr/bin/grep` hangi
     paketten, `grep` ne işe yarar — dpkg'nin kendi cevabı.
  2) ÖĞRENEN MODEL (genelleme): bilinmeyen dosya adı → en olası paket
     (ad-ayrık hold-out ile doğrulanır). Komut kaslarının temeli.

Saf stdlib; kayıt: zeka/paket.json (dizin/risk ailesi Laplace modeli).

## Sınıflar (Classes)

### Paket

**Ne işe yarar:** Dosya adı → paket frekans modeli (Laplace; risk/dizin ailesi).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_paket, main

**Açık metodlar:**
- `ogren`
- `skorlar`
- `tahmin`
- `sirala`
- `bilgi_ekle`
- `nedir`
- `save`
- `load`

**Özel metodlar:**
- `__init__`
- `_log`


## Fonksiyonlar (Functions)

### _alanli()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_paket, main

### durum_oku()

**Ne işe yarar:** dpkg status → {paket: {bolum, aciklama, oncelik}}.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_paket, main

### komut_dosyalari()

**Ne işe yarar:** Komut alanındaki dosyalar → [(dosya_yolu, paket)] (.list).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_paket, main

### komut_adi()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_paket, main

### ozellikler()

**Ne işe yarar:** Komut adı → özellikler (dizin/risk ailesi + kelime parçalama).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_paket, main
