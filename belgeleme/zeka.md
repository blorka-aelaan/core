# zeka.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/zeka.py`
- **Açıklama:** zeka.py — tüm zeka dosyaları tek klasörde: `zeka/`.

    zeka/brain.json          beyin ağırlıkları (Hebbian/delta)
    zeka/damak.json          isim-ödül modeli (egit.py üretir)
    zeka/risk.json           çalıştırılabilir risk modeli (egit_risk.py)
    zeka/guvenlik.json       şok kararı modeli (egit_guvenlik.py)
    zeka/guvenlik_veri.jsonl eğitim verisi (yaşam kaydı)
    zeka/dizin_kaynak.json   kaynak ailesi modeli (egit_dizin.py --kaynak)
    zeka/dizin_boyut.json    boyut kovası modeli (egit_dizin.py)
    zeka/uzuv.json           süreç sınıflandırıcı (egit_uzuv.py; Faz 2)

Tek gerçeklik: yüklerken `yol()` eski kök dizine geri düşer (göç
dönemi), kaydederken HEP zeka/ altına yazar — böylece dosyalar tek
yerde toplanır, eski kurulumlar da kırılmaz.

## Fonksiyonlar (Functions)

### yol()

**Ne işe yarar:** Model dosyası yolu: zeka/ varsa orası, yoksa eski kök konumu.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_paket, komut_tehlike, main, noral_beyn, olcum_sahne, sistem_hafiza, test_ag_cevre_entegre, test_hedef_kopru, test_sahne_sezgi, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, usb_beyn, uyku, uzuv

### kayit()

**Ne işe yarar:** Kayıt hedefi HEP zeka/ (yoksa oluştur).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_paket, komut_tehlike, main, noral_beyn, olcum_sahne, sistem_hafiza, test_ag_cevre_entegre, test_hedef_kopru, test_sahne_sezgi, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, usb_beyn, uyku, uzuv

### goc()

**Ne işe yarar:** Doğuşta çağrılır: eski kök konumdaki taze dosyaları zeka/'ya al.

Geçiş dönemi için: taşınmadan önce doğan canlı süreçler kodun eski
sürümüyle çalışır ve kök dizine yazar (brain.json, damak.json,
guvenlik_veri.jsonl). Göç yoksa bu yazmalar sessizce kaybolur.

- json modelleri: kökteki dosya zeka/'dakinden TAZEYSE onu alır
  (yalnizca_yeni=False → her koşulda alır, yedekleyerek)
- jsonl (guvenlik_veri): kayıp satırlar eklenir (yinelenen satır yok)
Döner: taşınan dosya adları listesi.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_paket, komut_tehlike, main, noral_beyn, olcum_sahne, sistem_hafiza, test_ag_cevre_entegre, test_hedef_kopru, test_sahne_sezgi, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, usb_beyn, uyku, uzuv
