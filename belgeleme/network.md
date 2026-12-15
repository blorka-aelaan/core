# network.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/network.py`
- **Açıklama:** CORE network — dışa yönlü ağ istemcisi.

Organizmanın dış sunuculara bağlanması, mesaj göndermesi,
heartbeat/keepalive ve otomatik yeniden bağlanmayı sağlar.

## Sınıflar (Classes)

### NetworkClient

**Ne işe yarar:** TCP istemci: otomatik yeniden bağlanma, heartbeat ve kuyruk.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

**Açık metodlar:**
- `start`
- `send`
- `stop`
- `stats`

**Özel metodlar:**
- `__init__`
- `_run`
- `_connect`
- `_start_workers`
- `_stop_workers`
- `_wait_until_disconnect`
- `_disconnect`
- `_try_send`
- `_recv_loop`
- `_send_loop`
- `_heartbeat_loop`


## Fonksiyonlar (Functions)

### send_once()

**Ne işe yarar:** Tek bir mesaj gönderip bağlantıyı kapatır.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
