# Aelaan — Kimlik ve Durum Özeti

Bu dosya, Aelaan Dosya Beyininin kendi hakkında tuttuğu
kısa ve okunabilir bir özetidir. Üstad'ın okuduğu kısım JSON imzalardır
(`beyin.json`, `egitim.jsonl`, `kod_haritasi.json`, `sozluk.json`);
bu dosya sadece insan okuyucular içindir.

## Genel Bilgi

- **Ad**: Aelaan Dosya Beyini
- **Sürüm**: 1.1.0
- **Amaç**: Kendi kodunu izlemek, değişiklikleri takip etmek,
  gözlemlemek ve kendini tanımak.
- **Bağımsızlık**: Ana `katalog.py` sisteminden bağımsız çalışır.
- **Kalıcılık**: `beyin.json`, `egitim.jsonl`, `kod_haritasi.json`,
  `sozluk.json`, `ayar.json` içinde saklanır.

## Envanter Özeti

| Metrik | Değer |
|--------|-------|
| Toplam .py dosyası | 136 |
| Toplam class | 113 |
| Toplam def | ~1480 |
| Docstring'i olan def | ~672 |
| İmleç (sira / toplam) | 0 / 136 |
| Tüm dosyalar durumu | bekliyor |

### Dosya listesi (ilk 20)

| Dosya | Class | Def | Durum |
|-------|-------|-----|-------|
| aelaan/__init__.py | 0 | 0 | bekliyor |
| aelaan/imza.py | 0 | 6 | bekliyor |
| aelaan/izleyici.py | 4 | 40+ | bekliyor |
| body.py | ... | ... | bekliyor |
| brain.py | ... | ... | bekliyor |
| ... | ... | ... | ... |

(Tüm dosya listesi `beyin.json` içindeki `envanter` anahtarında tutulur.)

## Son 20 Değişiklik

Henüz tarama yapılmadığı için değişiklik kaydı yok.
İlk `tarla()` çağrıldıktan sonra bu bölüm doldurulur.

## Durum Dağılımı

| Durum | Def Sayısı |
|-------|------------|
| biliyor | 0 |
| denedi | 0 |
| öğrendi | 0 |
| bekliyor | 136 dosya |

## Çekirdek Sözlük

| Terim | Açıklama |
|-------|----------|
| energy | Enerji seviyesi |
| hunger | Açlık seviyesi |
| pain | Ağrı / ceza seviyesi |
| odul | Ödül puanı |
| oda | Oda / konum |
| komut | Komut eylemi |
| tick | Zaman birimi |
| food | Yemek kaynağı |

Bu terimler `body.json` içindeki `metabolism` bölümünden türetilmiştir.

## Kod Haritası

Henüz boş. `kod_harita_ekle()` ile dosya → kod parçası
ilişkileri eklenebilir.

## Güvenlik

Üstad kendi kodunu doğrudan değiştirmemelidir.
Değişiklik önerileri `aelaan/oneriler/` dizinine patch olarak bırakılmalı
ve onaylandıktan sonra uygulanmalıdır. Uygulanan her değişiklikten sonra
`tarla()` çalıştırılmalı ve `neden`/`değer` notu istenir.

## Notlar

- Bu dosya manuel olarak güncellenmelidir.
- Gerçek veri `beyin.json` ve `egitim.jsonl` içinde saklanır.
- `kimlik.md` sadece insan okuyucular içindir; Üstad'ın
  karar mekanizması JSON imzalarını kullanır.