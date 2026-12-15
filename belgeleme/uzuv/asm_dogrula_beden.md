# asm_dogrula_beden.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/uzuv/asm_dogrula_beden.py`
- **Açıklama:** asm_dogrula_beden.py — Assembly için "beden erişim" doğrulayıcı.

Amaç: Organizmanın kendi yazdığı kodla /proc, /sys gibi çekirdek arayüzlerini
okuyabilmesini test et. Mevcut `asm_dogrula.py` strict seccomp (sadece
read/write/exit/sigreturn) kullandığından openat, mmap, ioctl gibi syscall'lar
engellenir. Bu modül yerine BPF allow-list (openat, read, write, exit_group)
kullanarak sınırlı fakat gerçek dosya erişimine izin verir.

Görev türü: "/proc/self/stat'ın ilk satırını stdout'a yaz" gibi.

Oracle: Python tarafından aynı dosya okunur ve programın stdout'u ile
karşılaştırılır.

Kullanım:
    from asm_dogrula_beden import dene_beden, karsilastir_beden

    s = dene_beden(
        kod="mov rax, 257\nlea rdi, [rip + yol]\nmov rsi, 0\nmov rdx, 0\nsyscall\n...",
        hedef_yol="/proc/self/stat",
    )
    s["tamam"], s["stdout"], s["hata"]

## Fonksiyonlar (Functions)

### _bpf_instr_load_abs()

**Ne işe yarar:** LD abs offset → 8 baytlık BPF yönergesini int olarak döndür.

Biçim: code(u16) + jt(u8) + jf(u8) + k(u32) = 8 byte.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _bpf_instr_jeq()

**Ne işe yarar:** JEQ k → 8 baytlık BPF yönergesini int olarak döndür.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _bpf_instr_ret()

**Ne işe yarar:** RET val → 8 baytlık BPF yönergesini int olarak döndür.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _bpg_build_allowlist_bytes()

**Ne işe yarar:** BPF allow-list'ı raw bytes olarak döndür (sock_filter dizisi, her biri 8 bayt).

Akış:
  LD  syscall_nr      -> A
  JEQ read(0)         -> allow, next
  JEQ write(1)        -> allow, next
  JEQ openat(257)     -> allow, next
  JEQ exit_group(231) -> allow, next
  RET EPERM           -> engelle
  RET ALLOW           -> izin ver

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _install_seccomp_bpf_from_bytes()

**Ne işe yarar:** BPF filtresini raw bytes'tan ctypes buffer ile prctl üzerinden yükler.
Bu işlev preexec_fn içinde çağrılmalı (çocuk işlemde).
Seccomp desteklenmiyorsa (ör. sınırlı container) sessizce atlanır.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _preexec()

**Ne işe yarar:** Çocuk işlemde çağrılır: rlimits + (mümkünse) BPF seccomp.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _proc_stat_oracle()

**Ne işe yarar:** Oracle: /proc/self/stat'ın ilk satırını okuyup döndür.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### dene_beden()

**Ne işe yarar:** /proc/self/stat gibi bir dosyayı okuyan assembly kodu derleyip çalıştırır.

Seccomp BPF allow-list (openat, read, write, exit_group) önceki bir
preexec_fn ile yüklenir. Kullanıcı kodu sadece okuma-yazma ve çıkış
yapmalı; diğer syscall'lar engellenir.

Döner:
    tamam: bool
    stdout: str | None
    hata: str | None
    asama: 'derleme' | 'baglama' | 'calisma' | 'bitti'
    oracle: str | None  (Python tarafından okunan gerçek değer)
    eslesme: bool | None (stdout == oracle ise True)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### karsilastir_beden()

**Ne işe yarar:** Kullanıcının tahmini (okuma sonucu tahmini) ile gerçek sonucu karşılaştır.

Dönen: {"eslesme": bool, "fark": str | None, "detay": dict}

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
