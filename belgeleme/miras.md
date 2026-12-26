# miras.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/miras.py`
- **Açıklama:** miras.py — Ölüm bilinci ve miras aktarımı.

Organizmanın "sonuna ereceğim" bilinci ve ölümden önce aktarılacak
bilgi deposu. Ölüm riski arttıkça acil hedeflerin önceliği artar;
ölüm anında kalıcı bilgi (hedefler, değerler, biyografi, dersler)
`zeka/miras.json`'a yazılır. Yeni bir organizma bu dosyayı okuyup
öncekinin deneyiminden devam edebilir.

Salt-okunur davranış değiştirmez: yalnızca okur/yazar, kararları
 etkileyen bir "ölüm riski" sinyali üretir.

## Sınıflar (Classes)

### Miras

**Ne işe yarar:** Ölümden önce aktarılacak kalıcı bilgi deposu.

Alanlar:
  * hedefler: organizmanın son anki hedefleri ve ilerlemeleri
  * deger_profili: değer ve mizac profili
  * biyografi: öz-biyografi özeti
  * dersler: önemli deneyimler (ne çalıştı, ne çalışmadı)
  * olum: ölüm bilgisi (sebep, tik, yas)
  * versiyon: miras format sürümü

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism

**Açık metodlar:**
- `guncelle_hedefler`
- `guncelle_degerler`
- `guncelle_biyografi`
- `ekle_ders`
- `kaydet_olum`
- `durum`
- `miras_oku`
- `miras_degeri`

**Özel metodlar:**
- `__init__`
- `_yukle`
- `kaydet`

## Miras Değeri

`miras_degeri()` metodu bırakılacak mirasın değerini 0..1 aralığında hesaplar:

  * Tamamlanan hedef oranı (%50 ağırlık)
  * Öğrenilen ders yoğunluğu (%30 ağırlık, 50 ders = tam puan)
  * Değer profili yoğunluğu (%20 ağırlık, tüm değerler 0.5 üzeri = iyi)

Değerli bir miras varsa organizmanın yaşamak için bir nedeni vardır:
bu mirası geçirebilmek için devam etmelidir.

## Ölüm Riski Sinyali

`olum_risk_sinyali(drives, yasam)` fonksiyonu 0..1 arası ölüm riski üretir:

  * Enerji / energy_cap oranı (düşük = yüksek risk, %40 ağırlık)
  * Açlık (yüksek = yüksek risk, %30 ağırlık)
  * Acı (yüksek = yüksek risk, %20 ağırlık)
  * Yaş / maks_yas oranı (yüksek = yüksek risk, %10 ağırlık)

## Ölüm Anında İşlemler

1. `miras.kaydet_olum()` ile ölüm bilgisi kaydedilir
2. Biyografi özeti mirasa yazılır
3. `miras.kaydet()` ile diske kalıcılaştırılır
4. `miras_yazildi` journal kaydı yapılır

## Canlanma (Yakın-Ölüm Deneyimi)

Enerji bittiğinde organizma canlanabilir:
1. `miras.ekle_ders("yakın_olum", ...)` ile ders kaydedilir
2. `miras.kaydet_olum("enerji_bitisi_canlanma", ...)` ile ölüm kaydı yapılır
3. `drives.canlanma_sonra_etki()` ile geçici temkin etkisi uygulanır (50 tik, %15 temkin)
4. Yaşam isteği %10 düşer (yakın-ölüm sarsıntısı)

## Dosya

- `zeka/miras.json`: Kalıcı miras deposu
