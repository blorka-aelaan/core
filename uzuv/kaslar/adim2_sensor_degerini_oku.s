# =============================================================================
# Adım 2: Sensör Değerini Okuma
# Belirli bir sensör dosyasını açar ve içindeki değeri okur.
# Örnek hedef: /sys/class/thermal/thermal_zone1/temp
# Kullanılan syscall'lar: openat, read, write, exit_group
# =============================================================================

.intel_syntax noprefix

.section .rodata
sensör_yolu:
    .asciz "/sys/class/thermal/thermal_zone1/temp"
format_satır:
    .asciz "DEGER:%s\n"

.section .bss
.lcomm tampon, 4096

.section .text
.globl _start
_start:
    # --- Sensör dosyasını aç ---
    mov rax, 257              # openat
    mov rdi, 0                # AT_FDCWD
    lea rsi, [rip + sensör_yolu]
    mov rdx, 0                # O_RDONLY
    syscall
    test rax, rax
    js _hata
    mov r12, rax              # fd'yi sakla

    # --- Değeri oku ---
    mov rax, 0                # read
    mov rdi, r12
    lea rsi, [rip + tampon]
    mov rdx, 4096
    syscall
    test rax, rax
    jle _kapat
    mov r13, rax              # okunan bayt sayısı

    # --- Değeri stdout'a yaz ---
    mov rax, 1                # write
    mov rdi, 1                # stdout
    lea rsi, [rip + tampon]
    mov rdx, r13
    syscall

_kapat:
    mov rax, 231              # exit_group
    mov rdi, 0
    syscall

_hata:
    mov rax, 60               # exit
    mov rdi, 1
    syscall
