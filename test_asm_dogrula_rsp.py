#!/usr/bin/env python3
"""asm_dogrula harness'i: rsp'yi bozan kullanıcı kodu, epilog yığını yüzünden
çökmemeli. (as + ld gerekir.)  Çalıştırma: core/ dizininden
    python3 test_asm_dogrula_rsp.py
"""
import os
import sys

_BU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_BU, "uzuv"))

from asm_dogrula import dene  # noqa: E402


def test_rsp_bozan_kod_calisir():
    for kod in ("mov rsp, 5", "neg rsp", "and rsp, rax", "mov rsp, rsi", "xor rsp, rsp"):
        r = dene(kod, {"rax": 1, "rsi": 10})
        assert r["tamam"], (kod, r["hata"])


def test_rsp_bozulmasi_diger_yazmaclari_etkilemez():
    temel = dene("mov rax, 5\nadd rax, 3", {})
    cop = dene("mov rax, 5\nadd rax, 3\nmov rsp, 5", {})   # mov bayrak değiştirmez
    assert temel["tamam"] and cop["tamam"]
    for r in ("rax", "rbx", "rcx", "rdx", "rsi", "rdi", "rbp"):
        assert temel["yazmac"][r] == cop["yazmac"][r], r
    assert temel["bayrak"] == cop["bayrak"]


def test_regresyon_normal_programlar():
    assert dene("mov rax, 5\nadd rax, 3", {})["yazmac"]["rax"] == 8
    assert dene("push rax\npop rbx", {"rax": 42})["yazmac"]["rbx"] == 42
    assert dene("imul rax, rbx", {"rax": 6, "rbx": 7})["yazmac"]["rax"] == 42
    assert dene("sub rsp, 8\nadd rsp, 8", {})["tamam"]
    assert dene("l: jmp l", {})["hata"] == "zaman aşımı (sonsuz döngü?)"
    assert not dene("mov rax, [0]", {})["tamam"]          # gerçek geçersiz bellek hâlâ çöker


if __name__ == "__main__":
    hata = 0
    for ad, f in sorted(globals().items()):
        if ad.startswith("test_") and callable(f):
            try:
                f(); print("  ok   ", ad)
            except Exception as e:
                hata += 1; print("  HATA ", ad, "->", repr(e))
    print("\nTümü geçti" if not hata else f"\n{hata} test başarısız")
    sys.exit(1 if hata else 0)
