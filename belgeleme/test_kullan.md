# test_kullan.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_kullan.py`
- **Açıklama:** Aşama 1: genişleyen komut/hedef uzayı + tek kaynak maskesi.

Kontroller:
1) BEYAZ büyüdü: tail/stat/du eklendi
2) Maske tek kaynaktan (harita) gelir: DOSYA_OLC → {stat,wc,du},
   PAKET_VERSIYON → {dpkg,apt-cache} (ZINCIR kısıtı KALKTI — global)
3) DOSYA_OKU kapıları örneğe göre açılır: head yok↔kapalı, tail yok↔kapalı
4) DOSYA_OLC uçtan uca: stat/wc/du üçü de aynı bayt sayısını doğrular
5) PAKET_VERSIYON uçtan uca: dpkg -s ve apt-cache policy sürümü doğrular
6) bilinmeyen komut güvenle ["true"] (kaza ödülü yok)
7) ödül/deneme akışı: doğru→ODUL, başarıda don() ile hedef tazelenir
8) zincir hedefi (SUREC_SAY) maskeyi haritadan alır; wc dışı ara veri
   ILERLEME kazandırır (Aşama 2 bozulmadı)
9) TAMPON GATING (2026-10-15): ara bellek doluyken veri üretmek
   ÖDÜLSÜZ — üretim döngüsü ILERLEME ile beslenemez
10) gz dosya: _h_dosya_oku sihirbaytını tanır → kapı TEK: zcat;
    zcat çözülmüş çıktıda örnek satırı verince kazanır
11) zincir haritalarından head DÜŞTÜ (333+405 deneme, 0 kazanç);
    DOSYA_OKU'daki head kapısı (örnek varsa) duruyor

## Sınıflar (Classes)

### _Duvar

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

**Açık metodlar:**
- `calistir`


### _Atla

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

**Açık metodlar:**
- `calistir`


## Fonksiyonlar (Functions)

### yeni_kullan()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### komut_eylemleri()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
