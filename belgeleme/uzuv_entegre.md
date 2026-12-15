# uzuv_entegre.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/uzuv_entegre.py`
- **Açıklama:** CORE Uzuv-Main Entegrasyonu

main.py'de değiştirilmeden, door.py send ile 'asm:' komutlarını
işleyerek uzuv modülünü entegre eder.

Kullanım:
    python3 uzuv_entegre.py          # standalone test

    door.py send asm:sorgula RAX     # register sorgula
    door.py send asm:derle "mov rax, 5"  # derleme simülasyonu
    door.py send asm:dene True|xor rax, rax  # başarı kaydı
    door.py send asm:dene False|mov [rax],[rbx]|bellekten belleğe aktarılamaz  # hata kaydı
    door.py send asm:hata_var "mov [rax],[rbx]"  # hata kontrolü
    door.py send asm:rapor           # uzuv raporu

## Fonksiyonlar (Functions)

### isle()

**Ne işe yarar:** 'asm:' önekli mesajı işler ve cevap döndürür.

Args:
    mesaj: 'asm:' önekli komut (örn. 'asm:sorgula RAX')

Dönüş: dict (cevap)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
