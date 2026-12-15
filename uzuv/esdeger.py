"""Davranışsal denklik (observational equivalence) ile BFS program sentezi — PROTOTİP.

Fikir: aynı eğitim girdilerinde aynı (rax, rbx) durum vektörünü üreten iki program,
sonraki her komutta aynı davranır (Seviye 1 komutları yalnızca bu iki yazmacı
okuyup yazar, bayrak/bellek yok). Bu yüzden her durum vektöründen yalnızca ilk
(en kısa) programı tutmak aramayı kayıpsız budar.

Kaynak komut fonksiyonları asm_ogren.OPS'tan gelir (anlamsal sapma olmasın diye).
"""
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import asm_ogren as ao

MASK = ao.MASK
KAYITLAR = ("rax", "rbx")


def seviye_ops(level: int = 1):
    return ao.ops_for_level(level, ao.OPS, ao.CURRICULUM)


def _baslangic(ornekler: Sequence[Dict[str, Any]]) -> Tuple[int, ...]:
    sig: List[int] = []
    for ex in ornekler:
        sig.append(ex["rax"] & MASK)
        sig.append(ex["rbx"] & MASK)
    return tuple(sig)


def _hedef(ornekler: Sequence[Dict[str, Any]]):
    """Beklenen çıktı: örnek başına {kayıt_indeksi: değer}; None ise görev uygun değil."""
    hedef = []
    for ex in ornekler:
        exp = ex["cikti"]
        # Seviye 1 yalnızca rax/rbx'e dokunur; diğer yazmaçlar 0 kalmalı
        if any(v & MASK != 0 for k, v in exp.items() if k not in KAYITLAR):
            return None
        hedef.append({KAYITLAR.index(k): v & MASK for k, v in exp.items() if k in KAYITLAR})
    return hedef


def _uygula(fn, sig: Tuple[int, ...]) -> Tuple[int, ...]:
    out: List[int] = []
    for i in range(0, len(sig), 2):
        s = {"rax": sig[i], "rbx": sig[i + 1]}
        fn(s)
        out.append(s["rax"] & MASK)
        out.append(s["rbx"] & MASK)
    return tuple(out)


def _tutuyor(sig: Tuple[int, ...], hedef) -> bool:
    for j, exp in enumerate(hedef):
        for idx, val in exp.items():
            if sig[2 * j + idx] != val:
                return False
        
    return True


def coz(task, maks_derinlik: int = 3, ops=None, zaman_siniri: float = 120.0,
        maks_aday: int = 50, kabul=None) -> Dict[str, Any]:
    """BFS + durum tekilleştirme. En kısa eğitim-tutarlı programı (ve alternatifleri) arar."""
    ops = ops or seviye_ops(task.level)
    t0 = time.perf_counter()
    hedef = _hedef(task.training)
    if hedef is None:
        return {"uygun": False}
    sig0 = _baslangic(task.training)
    gorulen = {sig0}
    katman: List[Tuple[Tuple[int, ...], Tuple[int, ...]]] = [(sig0, ())]
    degerlendirme = 0
    katman_boyut = [1]
    adaylar: List[Tuple[int, ...]] = []   # op indeks dizileri
    bulundu_derinlik = None
    sahte = 0                              # eğitime tutup kabul testini geçemeyen aday sayısı

    def _aday(prog_k, derinlik) -> bool:
        """Aday eğitime tutuyor. kabul varsa gizli örneklerle sınar; True = arama bitsin."""
        nonlocal bulundu_derinlik, sahte
        if kabul is not None and not kabul(prog_k):
            sahte += 1
            return False
        adaylar.append(prog_k)
        bulundu_derinlik = derinlik
        return True

    if _tutuyor(sig0, hedef):  # boş program
        return {"uygun": True, "derinlik": 0, "adaylar": [()], "degerlendirme": 0,
                "katman_boyut": katman_boyut, "sure": 0.0, "zaman_asimi": False}

    for derinlik in range(1, maks_derinlik + 1):
        son = derinlik == maks_derinlik
        yeni: List[Tuple[Tuple[int, ...], Tuple[int, ...]]] = []
        for sig, prog in katman:
            if time.perf_counter() - t0 > zaman_siniri:
                return {"uygun": True, "derinlik": bulundu_derinlik, "adaylar": adaylar,
                        "degerlendirme": degerlendirme, "katman_boyut": katman_boyut,
                        "sure": time.perf_counter() - t0, "zaman_asimi": True}
            for k, (_p, _c, fn) in enumerate(ops):
                if son:
                    # son katman: önce ilk örnekte ucuz ön-eleme
                    s = {"rax": sig[0], "rbx": sig[1]}
                    fn(s)
                    degerlendirme += 1
                    exp0 = hedef[0]
                    ok = True
                    for idx, val in exp0.items():
                        if (s["rax"] if idx == 0 else s["rbx"]) & MASK != val:
                            ok = False
                            break
                    if not ok:
                        continue
                    ns = _uygula(fn, sig)
                    if _tutuyor(ns, hedef):
                        _aday(prog + (k,), derinlik)
                        if len(adaylar) >= maks_aday or (kabul is not None and adaylar):
                            break
                else:
                    ns = _uygula(fn, sig)
                    degerlendirme += 1
                    if ns in gorulen:
                        continue
                    gorulen.add(ns)
                    yeni.append((ns, prog + (k,)))
                    if _tutuyor(ns, hedef):
                        _aday(prog + (k,), derinlik)
            if len(adaylar) >= maks_aday or (kabul is not None and adaylar):
                break
        katman_boyut.append(len(yeni) if not son else 0)
        if bulundu_derinlik is not None:
            break
        katman = yeni
    return {"uygun": True, "derinlik": bulundu_derinlik, "adaylar": adaylar,
            "degerlendirme": degerlendirme, "katman_boyut": katman_boyut,
            "sure": time.perf_counter() - t0, "zaman_asimi": False, "sahte": sahte}


def secret_ile_sec(task, sonuc, ops, emulator) -> Optional[List[str]]:
    """Eğitim-tutarlı adaylardan, gizli örneklerde de tutan ilkini (kod satırları) döndürür."""
    for aday in sonuc.get("adaylar", []):
        program = [ops[k] for k in aday]
        if emulator.matches(program, task.secret, KAYITLAR):
            return [ops[k][1] for k in aday]
    return None
