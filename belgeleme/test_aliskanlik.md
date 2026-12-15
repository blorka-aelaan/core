# test_aliskanlik.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_aliskanlik.py`
- **Açıklama:** Aşama 6 — alışkanlaşma + sıkılma dinamiği regresyon testi.

Kontroller:
1) Atölye alışkanlaşması: değişken Δ'lı tekrar eden eylem (yarat) ödül
   tabanına oturur → ödül ~0'a iner (sonsuz ödül çeşmesi KAPALI)
2) Taban .beklenen.json'da kalıcı ("taban" alanı) — yeniden açılışta
   alışkanlık korunur
3) Gerçek anomali (tabanı büyük ölçüde aşan sürpriz) hâlâ tam ödül alır
   — alışkanlaşma keşfi öldürmez, yalnız rutin gürültüyü öldürür
4) drives.sikilan kesirli novelty: 1.0 eski davranış (−0.20), 0.4 kısmi
   (−0.08), 0 birikir
5) brain stimulus kademeli sıkılma jetonu: <0.33 yok, 0.33-0.66
   sikilma:1, >=0.66 sikilma:2 (eski hep-Y sinyali kalktı)

Kaynak ASCII-only değil (Türkçe yorumlar) — dosya UTF-8.

## Sınıflar (Classes)

### J

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

**Açık metodlar:**
- `log`

**Özel metodlar:**
- `__init__`


### Dz

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

**Açık metodlar:**
- `bins`

