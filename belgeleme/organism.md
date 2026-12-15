# organism.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/organism.py`
- **Açıklama:** CORE organism — ana yaşam döngüsü (tick orchestration).

main.py'deki while döngüsünü ayrıştırır:
  * sinyal toplama (36 boyutlu vektör)
  * karar verme (alt beyin + üst beyin override)
  * eylem yürütme ve ödül hesaplama
  * öğrenme (mind.learn, ust.ogren, meta, oz_hedef)
  * sağlık sinyalini AraBeyin üzerinden üst-beyne iletme
  * periyodik kayıt, replay, konsolidasyon

ASM işi ana döngüyü bloklamadan ayrı işçide çalışır. Ana beyin
`UzuvKomutu` gönderir; uzuv sonucu `UzuvSonucu` olarak yanıt kuyruğuna
bırakır ve ana beyin bu yanıtı sonraki tikte alır. Canlı ana-beyin ağı
nesnesi ASM işçisine aktarılmaz.

  Sağlık durumu ayrı bir kanaldır: `mind` beyni sağlık sinyali üretir,
  AraBeyin yalnızca ilk/değişen sinyali `NöralUstBeyn.beyin_sinyali_al`
  aracılığıyla iletir. Bu kanal eylem veya komut yönlendirmez.

  Door üzerinden gelen `gorev` metinleri, en fazla 8 bekleyen öğe tutan
  öneri kutusuna alınır. Ana beyin yalnızca öneri varlığı sinyalini görür;
  alt beyin en son öneriden en çok dört normalize anahtar sözcük alır.
  Metnin tamamı durum raporunda yer alır; hiçbir öneri otomatik hedefe/komuta
  dönüştürülmez.

## Sınıflar (Classes)

### Organism

**Ne işe yarar:** CORE organizmanın ana yaşam döngüsü.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, test_golge_arsiv, test_homeostasis_exploration, test_learning_quality, test_organism_asm, test_organism_sleep, test_surec

**Açık metodlar:**
- `tik_at`

**Özel metodlar:**
- `__init__`
- `_status`
- `_door_kuyrugunu_isle`
- `_gorev_onerisi_ekle`
- `_gorev_onerileri_snapshot`
- `_hesapla_feasible`
- `_epsilon_tik`
- `_yerel_surecleri_izle`
- `_uzuv_riskini_guncelle`
- `_ag_envanteri_guncelle`
- `_uykuyu_denetime_al`
- `_beden_duyularini_olcer`
- `_asm_ogren_komutunu_calistir`
- `_asm_ogren_komutunu_baslat`
- `_asm_ogren_komutu_uret`
- `_asm_komutunu_yurut`
- `_agir_is_durumunu_topla`
- `_uzuv_sonuclarini_isle`
- `_beyin_saglik_guncelle`
- `_sensor_kesif_calistir`
- `_periyodik_10`
- `_tutarlilik_denetle`
- `_arsiv_retansiyon`
- `_kesif_araligi`
- `_beslenmeyi_sinirla`
- `_surpriz_ust`
- `_topla_sinyal_ust`
- `_topla_sinyal`

