# =============================================================================
# Adım 3: Sensörü Yorumla ve Kullan
# Sensör dosyasını okur, değeri parşeler, eşiklere göre sınıflandırır:
#   < 55000: SERIN
#   55000-70000: NORMAL
#   70000-80000: SIKAK
#   >= 80000: KRITIK
# Sonucu stdout'a yazar.
# Kullanılan syscall'lar: openat, read, write, exit_group
# =============================================================================

.intel_syntax noprefix

.section .rodata
sensör_yolu:
    .asciz "/sys/class/thermal/thermal_zone1/temp"
msg_serin:
    .asciz "SINIF:SERIN\n"
msg_normal:
    .asciz "SINIF:NORMAL\n"
msg_sıcak:
    .asciz "SINIF:SIKAK\n"
msg_kritik:
    .asciz "SINIF:KRITIK\n"
msg_hata:
    .asciz "SINIF:HATA\n"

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
    js _yaz_hata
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

    # --- ASCII sayısını integer'a çevir (basit parşör) ---
    # R14 = sonuç, R15 = işaretçi
    xor r14, r14              # sonuç = 0
    lea r15, [rip + tampon]   # işaretçi = tampon
    xor rbx, rbx              # basamak sayacı

_parse_döngüsü:
    cmp r15, [rip + tampon + 0]  # başlangıç kontrolü (basit)
    movzx rbx, byte ptr [r15]
    test rbx, rbx
    jz _sınıflandır               # null terminated
    cmp rbx, 10                   # newline
    je _sınıflandır
    cmp rbx, 48                   # '0'
    jl _atla_karakter
    cmp rbx, 57                   # '9'
    jg _atla_karakter
    sub rbx, 48                   # ASCII -> digit
    imul r14, r14, 10             # sonuç = sonuç * 10
    add r14, rbx                  # sonuç += digit
_atla_karakter:
    inc r15
    jmp _parse_döngüsü

_sınıflandır:
    # Eşik karşılaştırmaları (milisanigrat)
    # r14 = okunan değer
    cmp r14, 80000
    jge _kritik
    cmp r14, 70000
    jge _sıcak
    cmp r14, 55000
    jge _normal
    # < 55000
    jmp _serin

_serin:
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip + msg_serin]
    mov rdx, 12
    syscall
    jmp _kapat

_normal:
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip + msg_normal]
    mov rdx, 13
    syscall
    jmp _kapat

_sıcak:
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip + msg_sıcak]
    mov rdx, 12
    syscall
    jmp _kapat

_kritik:
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip + msg_kritik]
    mov rdx, 12
    syscall
    jmp _kapat

_kapat:
    mov rax, 231              # exit_group
    mov rdi, 0
    syscall

_yaz_hata:
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip + msg_hata]
    mov rdx, 10
    syscall
    mov rax, 231
    mov rdi, 1
    syscall

_hata:
    mov rax, 60               # exit
    mov rdi, 1
    syscall
