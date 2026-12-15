# home_world.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/home_world.py`
- **Açıklama:** Read-only, bounded observations of the local machine and approved web origins.

## Sınıflar (Classes)

### _PinnedHTTPSConnection

**Ne işe yarar:** HTTPS connection pinned to a previously validated public IP address.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: organism, test_home_world, test_learning_quality

**Açık metodlar:**
- `connect`

**Özel metodlar:**
- `__init__`


### HomeWorld

**Ne işe yarar:** Provide compact home-state features; external access is opt-in and GET-only.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: organism, test_home_world, test_learning_quality

**Açık metodlar:**
- `observe`

**Özel metodlar:**
- `__init__`
- `_positive_number`
- `_validated_sites`
- `_local_snapshot`
- `_public_address`
- `_fetch_site`
- `_fetch_sites`
- `_schedule_internet_refresh`


## Fonksiyonlar (Functions)

### _bucket()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: organism, test_home_world, test_learning_quality
