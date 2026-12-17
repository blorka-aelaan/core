# guvenlik.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/guvenlik.py`
- **Açıklama:** Güvenlik beyini — öğrenilmiş zarar-kararı modeli (saf Python).

Kural HİÇ yazılmaz: egit_guvenlik.py deney-simülasyonundan gelen
etiketlerle eğitilir; çalışma anında main bu modeli sorar:
    "bu durumda şok uygulamak güvenli mi?" → uygula / bekle

Özellik uzayı GENİŞLETİLEBİLİR: ileride cpu/ram/disk bin'leri ek
parametreyle gelebilir (features(..., ek={...})).

  guv = Guvenlik(); guv.load(); guv.karar_ver(E, H, sarsinti, yemek)
Kayıt: guvenlik.json (atomik). Yaşam verisi: guvenlik_veri.jsonl

Şok kararı 0.8 güvenlik eşiğini kullanır. Şok değerlendirilirken yemek
mevcudiyeti doğrudan kontrol edilir; yalnızca açlık durumunda yapılan yemek
aramasıyla karıştırılmaz. Eğitim verisi değişen bu anlamı korumak için
`SURUM=3` damgalıdır; eski sürüm karar kayıtları yeni modele alınmaz.

## Sınıflar (Classes)

### Guvenlik

**Ne işe yarar:** Delta öğrenmeli karar modeli: etiket 1=uygula, 0=bekle.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_guvenlik, main

**Açık metodlar:**
- `ogren`
- `tahmin`
- `karar_ver`
- `save`
- `load`

**Özel metodlar:**
- `__init__`


## Fonksiyonlar (Functions)

### marj_ozellik()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_guvenlik, main

### features()

**Ne işe yarar:** Durum → özellik anahtarları (bucket). Genişletilebilir.

NOT: 'marj' (E − şok) zaten enerji ve şoku BİRLİKTE taşır; ayrı 'e'/'s'
özellikleri koymak çapraz gürültü yapıp tehlikeli bölgede yanlış
karara yol açıyordu (E=101 & şok=120 durumu, küçük şoklu güvenli
durumlarla aynı 'e' kovasını paylaşıyordu). Bu yüzden sadeleştirildi.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_guvenlik, main

### veri_yaz()

**Ne işe yarar:** Yaşam kararı kaydı (eğitim verisine dönüşür) — append-only.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_guvenlik, main
