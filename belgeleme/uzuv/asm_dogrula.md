# asm_dogrula.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/uzuv/asm_dogrula.py`
- **Açıklama:** asm_dogrula.py — Assembly için "gerçeklik hakemi" (sadece Python stdlib + binutils: as, ld)

Fikir: Uzuv bir kodun ne yapacağını TAHMİN eder, bu modül kodu gerçekten
derleyip çalıştırır ve makinenin verdiği cevabı geri döndürür.
  - Derleme hatası  -> assembler'ın kendi mesajı (gerçek ders)
  - Çalışma hatası  -> sinyal adı (SIGSEGV vb.)
  - Başarı          -> çalışma sonrası tüm yazmaçlar + bayraklar

Sözdizimi: GAS Intel (noprefix). NASM'dan küçük farklar var:
  mov [rax], 5            -> mov qword ptr [rax], 5   (boyut belirtmek gerekir)
  mov rsi, msg            -> lea rsi, [rip + msg]     (etiketin adresi için)
Bu farklar da uzuv için gerçek derstir; assembler söyler.

Kullanım:
    from asm_dogrula import dene
    s = dene("mov rax, 5\nadd rax, 3", baslangic={"rbx": 7})
    s["tamam"], s["yazmac"]["rax"], s["bayrak"]["ZF"]

Bellek denemelerinde veri alanı, erişilen en yüksek adrese göre büyür ve 2 GiB
ile sınırlıdır. Büyük alanlar sanal bellekte demand-zero olarak kullanılır.

## Fonksiyonlar (Functions)

### _hata_ayikla()

**Ne işe yarar:** 'x.s:12: Error: ...' satırlarından sadece mesaj kısmını al.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_asm_dogrula_rsp

### _sinir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_asm_dogrula_rsp

### dene()

**Ne işe yarar:** Kodu derle + çalıştır. Her zaman bir sözlük döner:
tamam: bool
asama: 'derleme' | 'baglama' | 'calisma' | 'bitti'
hata:  str | None      (assembler mesajı ya da sinyal adı)
yazmac: {ad: int}      (başarılıysa; rsp, çalıştırma öncesi yığına göre göreli değil mutlak)
bayrak: {ad: 0/1}      (başarılıysa)
bellek: istenen/erişilen son bellek baytlarının adres-değer eşlemesi

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_asm_dogrula_rsp

### karsilastir()

**Ne işe yarar:** Tahmin {'rax': 8, 'ZF': 0, ...} ile gerçek sonucu karşılaştır.
Dönen: {anahtar: (tahmin, gercek)} sadece tutmayanlar. Boşsa tahmin tam doğru.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_asm_dogrula_rsp
