"""esdeger.py'nin genel hâli: Seviye 1-2 (yazmaç + bayrak + bellek) — PROTOTİP.

Durum (örnek başına): yazmaçlar [+ ZF/CF/OF] [+ bellek verisi + dokunulan adresler].
Bayrak ve bellek yalnızca GÖREV ÇIKTISINDA gerekiyorsa (bellek: ayrıca bellek komutları
aramaya dahilse) izlenir; aksi halde atılır -> hem hızlanır hem tekilleştirme güçlenir.
Aynı durum vektörünü üreten programlardan yalnızca ilki tutulur (davranışsal denklik).
Not: tekilleştirme kümesi durum vektörünün hash'ini saklar (64 bit; çakışma ihtimali ihmal edilebilir).
"""
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

try:
    from . import asm_ogren as ao            # paket olarak (uzuv.esdeger_genel)
except ImportError:                          # doğrudan betik / test olarak
    import asm_ogren as ao

MASK = ao.MASK
BAYRAK = ("ZF", "CF", "OF")
# Emülatörün fresh_state() değeriyle aynı: cmp/test gibi işlemler state[ra] ile doğrudan
# indeksler; rsp seviye 3'te geçerli bir yazmaç olduğundan state'te bulunmalı (yoksa KeyError).
RSP0 = 0x7FFF
FLAG_AILE = ("cmp:rr", "test:rr")
BELLEK_AILE = ("mov:[ra]-rb", "mov:[rb]-ra", "add:ra-[rb]", "add:[ra]-rb", "sub:ra-[rb]", "sub:[ra]-rb", "xor:ra-[rb]", "xor:[ra]-rb", "and:ra-[rb]", "and:[ra]-rb", "or:ra-[rb]", "or:[ra]-rb")


def _bellek_op_mu(op) -> bool:
    code = op[1].strip().lower()
    return "[" in code and not code.startswith("lea ")


class Problem:
    def __init__(self, task, bellek_ops_dahil: bool, tam_izle: bool = False):
        lv = ao.CURRICULUM[task.level]
        self.kayit = tuple(r for r in lv.registers if r != "rsp")
        self.R = len(self.kayit)
        self.N = len(task.training)
        exps = [ex["cikti"] for ex in task.training]
        self.bayrak_izle = tam_izle or any(f in e for e in exps for f in BAYRAK)
        self.bellek_cikti = any("bellek" in e for e in exps)
        self.bellek_izle = tam_izle or self.bellek_cikti or bellek_ops_dahil
        self.F = 3 if self.bayrak_izle else 0
        self.stride = self.R + self.F + (2 if self.bellek_izle else 0)
        self.uygun = True
        self.reg_exp, self.flag_exp, self.mem_exp, baslangic = [], [], [], []
        for ex in task.training:
            e = ex["cikti"]
            if any((v & MASK) != 0 for k, v in e.items()
                   if k not in self.kayit and k not in BAYRAK and k != "bellek"
                   and k not in ("rsp",)):
                self.uygun = False          # seviyenin dışındaki yazmaç sıfırdan farklı: çözülemez
            self.reg_exp.append([(i, e[r] & MASK) for i, r in enumerate(self.kayit) if r in e])
            self.flag_exp.append([(i, e[f]) for i, f in enumerate(BAYRAK) if f in e] if self.bayrak_izle else [])
            self.mem_exp.append(e["bellek"] if isinstance(e.get("bellek"), dict) else None)
            row = [ex.get(r, 0) & MASK for r in self.kayit]
            if self.F:
                row += [0, 0, 0]
            if self.bellek_izle:
                m = ao.SparseMemory(ex.get("bellek_girdi"))
                row += [tuple(sorted(m.data.items())), ()]
            baslangic.append(tuple(row))
        self.sig0 = tuple(x for row in baslangic for x in row)
        ops = ao.ops_for_level(task.level, ao.OPS, ao.CURRICULUM)
        self.ops = [o for o in ops
                    if (self.bayrak_izle or o[0] not in FLAG_AILE)
                    and (bellek_ops_dahil or tam_izle or not _bellek_op_mu(o))]
        self.mem_op = [_bellek_op_mu(o) for o in self.ops]

    # -- tek örnek -------------------------------------------------------
    def ornek_uygula(self, fn, is_mem: bool, sig, j: int):
        R, F, base = self.R, self.F, j * self.stride
        ad = self.kayit
        s = {ad[i]: sig[base + i] for i in range(R)}
        s["rsp"] = RSP0
        if F:
            s["ZF"], s["CF"], s["OF"] = sig[base + R], sig[base + R + 1], sig[base + R + 2]
        m = None
        if self.bellek_izle:
            d = sig[base + R + F]; t = sig[base + R + F + 1]
            if is_mem:
                m = ao.SparseMemory(); m.data = dict(d); m.touched = set(t); s["bellek"] = m
        try:
            fn(s)
        except IndexError:
            return None
        out = [s[ad[i]] & MASK for i in range(R)]
        if F:
            out += [s["ZF"], s["CF"], s["OF"]]
        if self.bellek_izle:
            if is_mem:
                out += [tuple(sorted(m.data.items())), tuple(sorted(m.touched))]
            else:
                out += [d, t]
        return tuple(out)

    def uygula(self, fn, is_mem: bool, sig):
        out: List[Any] = []
        for j in range(self.N):
            v = self.ornek_uygula(fn, is_mem, sig, j)
            if v is None:
                return None
            out.extend(v)
        return tuple(out)

    def uygula_hizli(self, fn, is_mem: bool, sig):
        """uygula'nın yerel-değişken önbellekli hali: iç döngüde self. erişimi yok,
        dict/slice yerine doğrudan indeksleme (pure-Python vektörleştirme)."""
        out: List[Any] = []
        N = self.N
        st = self.stride
        R = self.R
        F = self.F
        ad = self.kayit
        MASKL = MASK
        bellek = self.bellek_izle
        for j in range(N):
            base = j * st
            s = {ad[i]: sig[base + i] for i in range(R)}
            s["rsp"] = RSP0
            if F:
                s["ZF"], s["CF"], s["OF"] = sig[base + R], sig[base + R + 1], sig[base + R + 2]
            m = None
            if bellek:
                d = sig[base + R + F]; t = sig[base + R + F + 1]
                if is_mem:
                    m = ao.SparseMemory(); m.data = dict(d); m.touched = set(t); s["bellek"] = m
            try:
                fn(s)
            except IndexError:
                return None
            out.extend(s[ad[i]] & MASKL for i in range(R))
            if F:
                out += [s["ZF"], s["CF"], s["OF"]]
            if bellek:
                if is_mem:
                    out += [tuple(sorted(m.data.items())), tuple(sorted(m.touched))]
                else:
                    out += [d, t]
        return tuple(out)

    def ornek_tut(self, v, j: int) -> bool:
        R, F = self.R, self.F
        for idx, val in self.reg_exp[j]:
            if v[idx] != val:
                return False
        for pos, val in self.flag_exp[j]:
            if v[R + pos] != val:
                return False
        me = self.mem_exp[j]
        if me is not None:
            d = dict(v[R + F]); snap = {a: d.get(a, 0) for a in v[R + F + 1]}
            if snap != me:
                return False
        return True

    # Sütun-düz (vektörleştirme tarzı) doğrulama: sig'i parçalamaz, doğrudan indeksler.
    def tutuyor(self, sig) -> bool:
        st = self.stride
        R, F = self.R, self.F
        mem_off = R + F
        for j in range(self.N):
            base = j * st
            for i, val in self.reg_exp[j]:
                if sig[base + i] != val:
                    return False
            for p, val in self.flag_exp[j]:
                if sig[base + R + p] != val:
                    return False
            me = self.mem_exp[j]
            if me is not None:
                d = dict(sig[base + mem_off]); t = sig[base + mem_off + 1]
                if {a: d.get(a, 0) for a in t} != me:
                    return False
        return True


def _coz_faz(task, pr: Problem, maks_derinlik, bitis, kabul):
    ops = pr.ops
    uygula = pr.uygula_hizli        # yerel bağlama: self. erişimi yok
    tutuyor = pr.tutuyor
    ornek_uygula = pr.ornek_uygula
    ornek_tut = pr.ornek_tut
    mem_op = pr.mem_op
    hash_ = hash
    t0 = time.perf_counter()
    gorulen = {hash_(pr.sig0)}
    katman = [(pr.sig0, ())]
    sahte = 0; degerlendirme = 0; katman_boyut = [1]
    if not pr.uygun:
        return dict(bulundu=None, katman_boyut=katman_boyut, degerlendirme=0, sahte=0, zaman_asimi=False)
    if tutuyor(pr.sig0):
        return dict(bulundu=(0, ()), katman_boyut=katman_boyut, degerlendirme=0, sahte=0, zaman_asimi=False)
    for derinlik in range(1, maks_derinlik + 1):
        son = derinlik == maks_derinlik
        yeni = []
        for sig, prog in katman:
            if time.perf_counter() > bitis:
                return dict(bulundu=None, katman_boyut=katman_boyut, degerlendirme=degerlendirme,
                            sahte=sahte, zaman_asimi=True)
            for k, (_p, _c, fn) in enumerate(ops):
                im = mem_op[k]
                if son:
                    v0 = ornek_uygula(fn, im, sig, 0)
                    degerlendirme += 1
                    if v0 is None or not ornek_tut(v0, 0):
                        continue
                    ns = uygula(fn, im, sig)
                    if ns is None or not tutuyor(ns):
                        continue
                    p = prog + (k,)
                    if kabul is not None and not kabul([ops[i] for i in p]):
                        sahte += 1
                        continue
                    return dict(bulundu=(derinlik, p), katman_boyut=katman_boyut + [len(yeni)],
                                degerlendirme=degerlendirme, sahte=sahte, zaman_asimi=False)
                else:
                    ns = uygula(fn, im, sig)
                    degerlendirme += 1
                    if ns is None:
                        continue
                    h = hash_(ns)
                    if h in gorulen:
                        continue
                    gorulen.add(h)
                    p = prog + (k,)
                    # Ara derinlikte de çözüm kontrolü: 1-2 komutla çözülebilen
                    # görevler son katmana no-op eklenmedikçe yakalanabiliyor.
                    if tutuyor(ns):
                        if kabul is not None and not kabul([ops[i] for i in p]):
                            sahte += 1
                            continue
                        return dict(bulundu=(derinlik, p), katman_boyut=katman_boyut + [len(yeni)],
                                    degerlendirme=degerlendirme, sahte=sahte, zaman_asimi=False)
                    yeni.append((ns, p))
        katman_boyut.append(len(yeni) if not son else 0)
        katman = yeni
    return dict(bulundu=None, katman_boyut=katman_boyut, degerlendirme=degerlendirme,
                sahte=sahte, zaman_asimi=False)


def coz_genel(task, maks_derinlik: int = 3, zaman_siniri: float = 60.0,
              kabul: Optional[Callable[[List[Any]], bool]] = None) -> Dict[str, Any]:
    """Önce bellek komutsuz (bellek gerekmiyorsa), sonra bellek komutlarıyla arar.

    kabul(program_ops) -> bool : eğitime tutan adayı ek olarak sınar (ör. gizli örnekler).
    Döner: {"program": [OP...] | None, "derinlik", "faz", "katman_boyut", "degerlendirme", "sure", ...}
    """
    t0 = time.perf_counter(); bitis = t0 + zaman_siniri
    bellek_gerekli = any(("bellek" in ex["cikti"]) or ex.get("bellek_girdi") for ex in task.training)
    fazlar = [True] if bellek_gerekli else [False, True]
    toplam_deg = 0; son = None
    for faz_no, bops in enumerate(fazlar):
        pr = Problem(task, bellek_ops_dahil=bops)
        kalan = bitis - time.perf_counter()
        if kalan <= 0:
            break
        r = _coz_faz(task, pr, maks_derinlik, time.perf_counter() + (kalan if faz_no == len(fazlar) - 1 else kalan * 0.5), kabul)
        toplam_deg += r["degerlendirme"]; son = (r, pr)
        if r["bulundu"] is not None:
            d, p = r["bulundu"]
            return dict(program=[pr.ops[i] for i in p], derinlik=d, faz=("bellekli" if bops else "yazmaç"),
                        katman_boyut=r["katman_boyut"], degerlendirme=toplam_deg,
                        sure=time.perf_counter() - t0, sahte=r["sahte"], zaman_asimi=False)
    r, pr = son if son else ({"katman_boyut": [], "sahte": 0, "zaman_asimi": False}, None)
    return dict(program=None, derinlik=None, faz=None, katman_boyut=r["katman_boyut"],
                degerlendirme=toplam_deg, sure=time.perf_counter() - t0, sahte=r["sahte"],
                zaman_asimi=r["zaman_asimi"])
