# hedef_kopru.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/hedef_kopru.py`
- **Açıklama:** hedef_kopru.py — Öz hedeflerin üst beynin komut seçimine sınırlı etkisi.

Üst beyin komutu, ağın olasılık dağılımının `argmax`'ından seçer (`tool_bias` olasılığa
eklenir). `_hedef_oncelik_puani` ise yalnızca seçilmiş komutun GÜVENİNİ ölçekler; bu yüzden
hedef çekimi olasılığa küçük bir "bias" olarak eklenir (tool_bias'ın yanında).

Hedef türleri (bkz. oz_hedef.TOHUMLAR):
  * itici hedefler çeker : çevre → ag_tara, gossip ; beden → asm_ogren ; üreme → cocuk_olustur.
    Çekim = azami_bias × katsayı × aciliyet × soğuma. Aciliyet = 1 − seviye (ölçüm taze ise).
  * kısıt hedefleri sınırlar : zarar_verme / bütünlük seviyesi eşiğin altına düşerse ilgili
    komutların olasılığı AZALIR (veto); bütünlük bozuksa guvenli_mod/kisitla_dosya desteklenir.
  * yüksek etkili komutlar (sifirla, kod_duzenle) ASLA olumlu çekim almaz.
  * cocuk_olustur: itici hedef (tohum_ureme) ile pozitif bias alabilir; ancak
    tohum_beden seviyesi %50'nin altındaysa ek üreme-eşiği veto'su uygulanır.

Soğuma: aynı komut tekrar çekilmeden önce beklenir (asm_ogren 2 dakikalık bloklayıcı oturum).
Başlangıçta soğuma kurulur: yeniden başlatma hemen çekime yol açmaz.

Köprü salt yardımcıdır: hata verirse karar akışı çekimsiz sürer, ayarlardan kapatılabilir
(zeka/oz_hedef.json → "ayarlar": {"kopru": {"acik": false}}).

## Sınıflar (Classes)

### HedefKopru

**Ne işe yarar:** Hedef durumundan komut-bazlı olasılık bias'ı üretir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_hedef_kopru

**Açık metodlar:**
- `ayar`
- `komut_bias`
- `bias`
- `aciklama`
- `secim_bildir`

**Özel metodlar:**
- `__init__`
- `_seviye`
- `_soguma`

