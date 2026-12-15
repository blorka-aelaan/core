# talep.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/talep.py`
- **Açıklama:** talep.py — Keşif → Talep → Onay hattı (salt-okunur, KURULUM YOK).

Organizma yeni aleti KENDİSİ KEŞFEDER ama KENDİSİ KURMAZ:
  1) KEŞİF: aday komutun sistemde var mı (shutil.which), paketi kurulu mu
     (dpkg-query), depoda aday mı (apt-cache policy) — üçü de salt-okunur.
  2) TALEP: eksik ama işe yarar bulunan komut zeka/talep.json'a yazılır
     (gerekçe + hedef tipi + kurulum komutu ÖNERİSİ).
  3) ONAY: insan talepler.md'yi okur, "kur" der → sudo apt-get insan elinde.
     Organizma ASLA kendisi kurmaz, ASLA aday komutu çalıştırmaz.

Doktrin (bkz. kullan.py BEYAZ, golge.py duvarı): yetki insanda kalır;
organizma yalnızca "şu komut şu hedefi çözerdi, kurulu değil" der.
Yeni komut BEYAZ'a yine eski yoldan girer: argv builder + judge + test.

## Fonksiyonlar (Functions)

### _which()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_talep

### _dpkg_kurulu()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_talep

### _apt_aday()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_talep

### tara()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_talep

### oncelik_skoru()

**Ne işe yarar:** Talep oncelik puani (buyuk = once onaylanmali).

Kriterler:
  - hedef tipi: sistem operasyonel sorgular daha once
  - judge_var: mevcut hedef tipine uygun, BEYAZ girisi kolay
  - kurulum_onerisi var: tam kurulum rehberi hazir

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_talep

### oncelik_yazi()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_talep

### oncelik_nedeni()

**Ne işe yarar:** Kisa aciklama: bu talep neden once onaylanmali?

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_talep

### sirala()

**Ne işe yarar:** Talepleri oncelige gore sirala (buyukten kucuge; esitlikte komut ismi).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_talep

### kaydet()

**Ne işe yarar:** zeka/talep.json (atomik).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_talep

### raporla()

**Ne işe yarar:** talepler.md — insanın okuyup onaylayacağı rapor.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_talep

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_talep
