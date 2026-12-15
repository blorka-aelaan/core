# lifecycle.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/lifecycle.py`
- **Açıklama:** CORE lifecycle — doğum, uyku, ölüm ve kalıcılık yönetimi.

main.py'deki finally bloğu ve yaşam döngüsü işlemlerini ayrıştırır:
  * beyin / üst-beyin / diğer modellerin kaydedilmesi ve yüklenmesi
  * ölüm olayı ve kalibrasyon
  * kapı (door) durdurma ve temizlik

## Sınıflar (Classes)

### LifecycleManager

**Ne işe yarar:** Yaşam döngüsü ve kalıcılık yöneticisi.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: organism, test_lifecycle_archive

**Açık metodlar:**
- `save_all`
- `handle_death`
- `arsivle_gunlukler`
- `kapat`

**Özel metodlar:**
- `__init__`

