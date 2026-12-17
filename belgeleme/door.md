# door.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/door.py`
- **Açıklama:** CORE door — ev kapısı (kapsamlı sürüm).

Organizma yerel bir TCP sokette dinler; içeri gelen her paket "kapı çalmadır".
Çoklu istemci, JSON envelop protokolü, token kimlik doğrulaması,
IP bazlı rate limiting ve istatistiklerle donatılmıştır.

  python3 door.py send --token TOKEN "merhaba"   # kapıyı çal
  python3 door.py gorev "öneri metni"            # yürütülmeyen görev önerisi
  python3 door.py watch                          # günlüğü canlı izle

`gorev` mesajları yalnızca 500 karakterlik metin önerisi olarak kuyruğa alınır.
Door veya organizma bu metni komut olarak çalıştırmaz.
`shock` 0-200 arası sayısal enerji sarsıntısıdır; güvenlik modeli onaylayana
dek bekler ve enerji sıfıra düşmeyecek şekilde uygulanır. `ac`, damak modeli
etkinse en yüksek tahminli kutuyu bir kez açar. `feedback` yalnızca `iyi` veya
`kotu` değerini kabul eder.

## Sınıflar (Classes)

### ClientInfo

**Ne işe yarar:** Tek bir bağlı istemcinin durumu.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main

**Özel metodlar:**
- `__init__`


### Door

**Ne işe yarar:** TCP kapı: çoklu istemci, JSON protokol, kimlik ve rate limit.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main

**Açık metodlar:**
- `start`
- `is_alive`
- `stats`
- `stop`
- `gossip_ekle`
- `gossip_gonder`
- `gossip_zaman_dusti`
- `gossip_isle`

**Özel metodlar:**
- `__init__`
- `_serve`
- `_handle`
- `_dispatch`
- `_send_line`


## Fonksiyonlar (Functions)

### send()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main

### watch()

**Ne işe yarar:** Günlüğü canlı izle (tail -f).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main

### kesif_tara()

**Ne işe yarar:** Yerel ağda başka CORE organizması ara.

Her IP'ye 'kesif' mesajı gönder; yanıt verenleri topla.
Sonuç: [{ip, kimlik, jeton, hostname}, ...]

Güvenlik: yalnızca yerel ağ (RFC1918) taranır.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main
