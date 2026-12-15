# =============================================================================
# Adım 1: Sensör Türünü Bulma
# /sys/class/thermal/ ve /sys/class/hwmon/ dizinlerini listeler.
# Kullanılan syscall'lar: openat, read, write, exit_group
# =============================================================================

.intel_syntax noprefix

.section .rodata
dizin_thermal:
    .asciz "/sys/class/thermal/"
dizin_hwmon:
    .asciz "/sys/class/hwmon/"
format_satır:
    .asciz "%s\n"

.section .bss
.lcomm tampon, 4096

.section .text
.globl _start
_start:
    # --- /sys/class/thermal/ listesini oku ve yaz ---
    mov rax, 257              # openat
    mov rdi, 0                # AT_FDCWD
    lea rsi, [rip + dizin_thermal]
    mov rdx, 0                # O_RDONLY | O_DIRECTORY
    syscall
    test rax, rax
    js _hata_thermal
    mov r12, rax              # fd'yi sakla

    mov rax, 0                # read
    mov rdi, r12
    lea rsi, [rip + tampon]
    mov rdx, 4096
    syscall
    test rax, rax
    jle _kapat_thermal
    mov r13, rax              # okunan bayt

    mov rax, 1                # write
    mov rdi, 1                # stdout
    lea rsi, [rip + tampon]
    mov rdx, r13
    syscall

_kapat_thermal:
    mov rax, 231              # exit_group
    mov rdi, 0
    syscall

_hata_thermal:
    mov rax, 60               # exit
    mov rdi, 1
    syscall
