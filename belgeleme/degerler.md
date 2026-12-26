# degerler.md

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/zeka/degerler.json`
- **Açıklama:** Organizmanın deneyimle şekillenen değer ve mizac profili.

Organizmanın kendi değerlerini ve tavır tarzını (mizacı) tanımlar. Değerler
deneyimle şekillenir: `oz_biyografi.py`'deki `deger_ayarlari()` metodu
journal'i tarayarak delta önerileri üretir ve `lr=0.01` ile uygulanır.

## Değer Profili (deger_profili)

| Değer | Varsayılan | Açıklama |
|-------|------------|----------|
| hayatta_kalma | 1.0 | Hayatta kalmanın önemi |
| kanit | 0.9 | Kanıt/doğruluk önemi |
| kesif | 0.35 | Keşif önemi |
| otonomi | 0.6 | Otonomi önemi |

## Mizac (mizac)

| Değer | Varsayılan | Açıklama |
|-------|------------|----------|
| temkin | 0.35 | Temkinli davranış |
| merak | 0.35 | Merak duygusu |
| sebat | 0.5 | Sebet/kararlılık |

## Değerlerin Etkisi

`oz_hedef.deger_etkisi(baslik)` metodu bir hedefin değer profili üzerindeki
etkisini [-1, +1] aralığında hesaplar:

- "yaşam", "hayatta", "enerji", "denge" → hayatta_kalma değerini etkiler
- "güçlen", "yetkinlik", "komut", "asm", "çevre" → kanit değerini etkiler
- "keşif", "merak", "yeni", "öğren" → kesif değerini etkiler
- "kendi", "otonom", "çogal", "sosyal" → otonomi değerini etkiler

Mizac etkisi:
- "tehlike", "acil", "kritik" → temkin mizacından ceza
- "keşif", "merak", "yeni" → merak mizacından bonus

## Hedef Önceliğindeki Rol

`oz_hedef.otonom_kendi_hedef_uret()` metodunda değer profili hedef puanlamasını
etkiler. Yaşam isteği yüksekse güçlenme hedefleri daha önemli, düşükse daha az
önemli olur.

## Güncelleme

Her 1000 tikte bir `oz_biyografi.rapor_uret()` çağrıldıktan sonra
`deger_ayarlari()` metodu journal'i tarar ve şu metrikler bazında delta üretir:

- Ortalama ödül
- Başarı oranı
- Hata oranı
- Keşif oranı

Deltalar `lr=0.01` ile `deger_profili` ve `mizac`'e uygulanır ve
`zeka/degerler.json` dosyasına kalıcı yazılır.

## Dosya

- `zeka/degerler.json`: Değer ve mizac profili kalıcı deposu
