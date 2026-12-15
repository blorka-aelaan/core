#!/usr/bin/env python3
"""std_taban taraması + sensör ablasyonu  (olcum_sezgi.py ile aynı klasörde çalışır).

Protokol (hepsi tek koşuda, aynı veri, aynı prequential geçiş):
  * Tek kronolojik geçiş; hafıza t-bosluk'a kadarını bilir.  Değerlendirme yalnızca SAHNE sezgisi
    (HamKNN atlanır -> hızlı).  Ölçü: komut-içi (tabakalı) AUC, ödüllü vs nötr.
  * DEV = ilk %bolum satır (ayar/seçim burada), TEST = son satırlar (yalnızca seçilen yapılandırma).
  * Ablasyon: bir sensör boyutu tüm satırlarda 0'a sabitlenir -> z de Δ de sıfırlanır.
    fark = AUC(tam) - AUC(varyant), aynı satırlarda; >0 ise o boyut İŞE YARIYOR.
  * Güven aralığı: ardışık BLOKLARla bootstrap (ödül öbekleri otokorelasyonlu).
  * Tek-boyut ablasyonu YEDEKLİ sensörleri gizler (biri çıkınca diğeri telafi eder): bu yüzden
    --grup ile hem 'KALDIR' hem 'YALNIZ' (yalnızca o grup kalsın) varyantı da koşturulur.
  * Çoklu karşılaştırma: ~22 boyut -> %95 aralıkta ~1 yanlış pozitif beklenir; '*' kesin kanıt değil.

  python olcum_ablasyon.py --bosluk 100
  python olcum_ablasyon.py --taban 0.001,0.01,0.02,0.05 --grup "enerji=0,1;ag=5,6,7"
"""
import argparse
import json
import random
import sys
from bisect import bisect_left, bisect_right
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import noral_beyn as nb  # noqa: E402
import olcum_sezgi as olc  # noqa: E402

OLU, YOK = olc.OLU, olc.YOK


# ---------------------------------------------------------------- istatistik
def auc_hizli(poz, neg):
    if not poz or not neg:
        return None
    s = sorted(neg)
    g = 0.0
    for a in poz:
        lo, hi = bisect_left(s, a), bisect_right(s, a)
        g += lo + 0.5 * (hi - lo)
    return g / (len(poz) * len(s))


def tabakali(deger, odul, komut, idx):
    """Komut-içi AUC (poz×neg çift sayısıyla ağırlıklı). None değerli satırlar atlanır."""
    grup = {}
    for i in idx:
        v = deger[i]
        if v is None:
            continue
        if odul[i] > OLU:
            grup.setdefault(komut[i], ([], []))[0].append(v)
        elif abs(odul[i]) <= OLU:
            grup.setdefault(komut[i], ([], []))[1].append(v)
    top = agir = 0.0
    for p, n in grup.values():
        if p and n:
            w = len(p) * len(n)
            top += auc_hizli(p, n) * w
            agir += w
    return top / agir if agir else None


def blok_fark(a, b, odul, komut, satir_idx, tekrar, blok, rnd):
    """AUC(a) - AUC(b), ortak kapsam satırlarında, blok bootstrap %95 aralığı.
    Bloklar tik zamanında ardışık satir_idx dilimleridir; kapsam süzgeci sonra uygulanır
    (ödül öbeklerinin zaman uzunluğu korunur)."""
    sirali = list(satir_idx)
    ok = {i for i in sirali if a[i] is not None and b[i] is not None}
    n = len(sirali)
    if len(ok) < 2 * blok or n < blok:
        return None
    pa, pb = tabakali(a, odul, komut, sorted(ok)), tabakali(b, odul, komut, sorted(ok))
    if pa is None or pb is None:
        return None
    fark = []
    for _ in range(tekrar):
        ornek, cekilen = [], 0
        while cekilen < n:
            st = rnd.randrange(0, n - blok + 1)
            ornek.extend(i for i in sirali[st:st + blok] if i in ok)
            cekilen += blok
        if not ornek:
            continue
        da = [a[i] for i in ornek]
        db = [b[i] for i in ornek]
        o = [odul[i] for i in ornek]
        k = [komut[i] for i in ornek]
        ix = range(len(ornek))
        x, y = tabakali(da, o, k, ix), tabakali(db, o, k, ix)
        if x is not None and y is not None:
            fark.append(x - y)
    if not fark:
        return None
    fark.sort()
    return pa, pb, pa - pb, fark[int(.025 * (len(fark) - 1))], fark[int(.975 * (len(fark) - 1))], len(ok)


# ---------------------------------------------------------------- sahne / geçiş
_ORIG_INIT = nb.WelfordNormalizer.__init__
_TABAN = {"v": None}


def _yamali_init(self, *a, **kw):
    _ORIG_INIT(self, *a, **kw)
    if _TABAN["v"] is not None:
        self.std_taban = float(_TABAN["v"])


def taban_ayarla(v):
    """std_taban kurucuda atanan INSTANCE özniteliğidir; sınıfa atamak etkisiz. Kurucu TEK
    seviye yamalanır (ayar _TABAN'dan okunur) -> tekrar çağrıldığında yamalar iç içe birikmez."""
    nb.WelfordNormalizer.__init__ = _yamali_init
    _TABAN["v"] = v


def taban_birak():
    _TABAN["v"] = None
    nb.WelfordNormalizer.__init__ = _ORIG_INIT


def normalizerlar(obj, derin=3, gorulen=None):
    """Takipçinin içindeki WelfordNormalizer örneklerini bulur (etkin std_taban'ı denetlemek için)."""
    gorulen = set() if gorulen is None else gorulen
    if id(obj) in gorulen or derin < 0:
        return []
    gorulen.add(id(obj))
    bul = [obj] if isinstance(obj, nb.WelfordNormalizer) else []
    if hasattr(obj, "__dict__"):
        cocuk = list(vars(obj).values())
    elif isinstance(obj, dict):
        cocuk = list(obj.values())
    elif isinstance(obj, (list, tuple)) and len(obj) <= 64:
        cocuk = list(obj)
    else:
        cocuk = []
    for c in cocuk:
        bul += normalizerlar(c, derin - 1, gorulen)
    return bul


def etkin_taban(satir0, taban=None):
    """Yama (varsa) altında yeni bir takipçi kur, ilk satırı işle, içindeki std_taban değerlerini döndür."""
    taban_birak() if taban is None else taban_ayarla(taban)
    tr = nb.SahneTakipcisi()
    tr.guncelle(list(satir0["sinyal"]))
    return {n.std_taban for n in normalizerlar(tr)}


def sahneler_uret(satirlar, taban, maske=(), mod="tam"):
    taban_ayarla(taban)
    tr = nb.SahneTakipcisi()
    cikti = []
    for r in satirlar:
        s = list(r["sinyal"])
        for d in maske:
            s[d] = 0.0
        z, dl, sc = tr.guncelle(s)
        if mod == "tam":
            cikti.append(list(sc))
        elif mod == "z":
            cikti.append(list(z) + [0.0] * len(dl))
        else:  # "delta"
            cikti.append([0.0] * len(z) + list(dl))
    return cikti


def gecis(komut, odul, sahneler, bosluk):
    bel = olc.Bellek()
    cikti = []
    for t, c in enumerate(komut):
        j = t - bosluk
        if j >= 0 and komut[j] != YOK:
            bel.tik = j
            bel.kavram_kaydet(sahneler[j], komut[j], odul[j])
        cikti.append(None if c == YOK else bel.kavram_sezgi(sahneler[t]).get(c))
    return cikti


def kos(satirlar, komut, odul, bosluk, taban, maske=(), mod="tam"):
    return gecis(komut, odul, sahneler_uret(satirlar, taban, maske, mod), bosluk)


def kapsam(cikti, idx):
    return sum(1 for i in idx if cikti[i] is not None) / max(1, len(idx))


# ---------------------------------------------------------------- ana akış
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--journal", default="journal.jsonl")
    ap.add_argument("--bosluk", type=int, default=100)
    ap.add_argument("--taban", default="0.001,0.01,0.02,0.05")
    ap.add_argument("--bolum", type=float, default=0.7, help="DEV oranı")
    ap.add_argument("--boot", type=int, default=300)
    ap.add_argument("--blok", type=int, default=100)
    ap.add_argument("--grup", default="", help='ör. "enerji=0,1;ag=5,6"')
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    rnd = random.Random(a.seed)

    satirlar = []
    for l in open(a.journal, encoding="utf-8"):
        try:
            d = json.loads(l)
        except ValueError:
            continue
        if d.get("kind") == "ust_ogren" and len(d.get("sinyal", [])) == nb.SINYAL_BOYUT:
            satirlar.append(d)
    n = len(satirlar)
    odul = [float(r["odul"]) for r in satirlar]
    komut = [int(r["idx"]) for r in satirlar]
    k = int(n * a.bolum)
    dev, test = list(range(k)), list(range(k, n))
    poz = lambda idx: sum(odul[i] > OLU for i in idx)
    print(f"satır {n} | DEV {len(dev)} (ödüllü {poz(dev)}) | TEST {len(test)} (ödüllü {poz(test)}) "
          f"| bosluk {a.bosluk} | blok {a.blok}")
    if poz(dev) < 30 or poz(test) < 15:
        print("UYARI: ödüllü satır az; sonuçlar gürültülü olur.")

    # --- öz-denetimler (varsayımlarımı senin API'nde doğrular)
    z, dl, sc = nb.SahneTakipcisi().guncelle(list(satirlar[0]["sinyal"]))
    delta_ok = list(sc) == list(z) + list(dl)
    if not delta_ok:
        print("NOT: sahne != z+Δ birleşimi, z/Δ ablasyonu atlanacak.")
    tabanlar = [float(x) for x in a.taban.split(",") if x]
    mevcut = etkin_taban(satirlar[0])               # yamasız, kodun kendi varsayılanı
    eski = next(iter(mevcut)) if len(mevcut) == 1 else None
    print(f"mevcut std_taban (kod): {mevcut or 'bulunamadı'}")
    for t in (tabanlar[0], tabanlar[-1]):
        e = etkin_taban(satirlar[0], t)
        print(f"  öz-denetim: istenen {t:g} -> takipçideki etkin {sorted(e) or 'normalizer bulunamadı'}")
        if e and e != {t}:
            raise SystemExit("std_taban istenen değere ayarlanamadı: takipçi normalizer'ı farklı yoldan kuruyor.")
    # Yansıma denetimi: kullanıcının listesinden bağımsız, birbirinden uzak iki değerle (tek
    # --taban verilse de aynı sayıyı karşılaştırıp yanlış alarm vermesin).
    s1 = sahneler_uret(satirlar[:200], 1e-4)
    s2 = sahneler_uret(satirlar[:200], 1e-1)
    if max(abs(x - y) for u, v in zip(s1, s2) for x, y in zip(u, v)) < 1e-9:
        raise SystemExit("std_taban değişikliği sahneye YANSIMIYOR (başka sabit?). taban_ayarla()'yı düzelt.")

    # --- 1) std_taban taraması (seçim yalnızca DEV'de)
    print("\n=== 1) std_taban taraması (DEV, komut-içi AUC) ===")
    sonuc = {}
    for t in tabanlar:
        c = kos(satirlar, komut, odul, a.bosluk, t)
        sonuc[t] = c
        print(f"  taban {t:<7g} AUC {tabakali(c, odul, komut, dev):.3f}   kapsam {kapsam(c, dev):.0%}")
    en = max(tabanlar, key=lambda t: tabakali(sonuc[t], odul, komut, dev) or 0)
    print(f"  -> DEV'de en iyi taban: {en:g}" + (f"  (kodun mevcut değeri: {eski:g})" if eski is not None else ""))
    tam = sonuc[en]

    # --- 2) ablasyon (DEV)
    canli = [d for d in range(nb.SINYAL_BOYUT)
             if max(r["sinyal"][d] for r in satirlar[:k]) - min(r["sinyal"][d] for r in satirlar[:k]) > 1e-9]
    isim = {getattr(nb, ad): ad[4:] for ad in dir(nb) if ad.startswith("IDX_") and isinstance(getattr(nb, ad), int)}
    varyant = [(f"boyut {d}" + (f" ({isim[d]})" if d in isim else ""), dict(maske=(d,))) for d in canli]
    for g in filter(None, a.grup.split(";")):
        ad, _, idx = g.partition("=")
        gi = tuple(int(x) for x in idx.split(","))
        varyant.append((f"GRUP {ad} KALDIR", dict(maske=gi)))
        varyant.append((f"YALNIZ {ad}", dict(maske=tuple(d for d in canli if d not in gi))))
    if delta_ok:
        varyant += [("yalnız z (Δ yok)", dict(mod="z")), ("yalnız Δ (z yok)", dict(mod="delta"))]
    print(f"\n=== 2) ablasyon (DEV, taban {en:g}): fark = AUC(tam) − AUC(varyant); >0 ⇒ işe yarıyor ===")
    print(f"  tam model AUC {tabakali(tam, odul, komut, dev):.3f}, kapsam {kapsam(tam, dev):.0%}   "
          f"({len(varyant)} varyant, ~{len(varyant)} geçiş)")
    satir_ciktilari = []
    for ad, kw in varyant:
        c = kos(satirlar, komut, odul, a.bosluk, en, **kw)
        r = blok_fark(tam, c, odul, komut, dev, a.boot, a.blok, rnd)
        satir_ciktilari.append((ad, kw, c, r))
    satir_ciktilari.sort(key=lambda x: -(x[3][2] if x[3] else -9))
    for ad, kw, c, r in satir_ciktilari:
        if r is None:
            print(f"  {ad:28s} (ortak kapsam yetersiz)")
            continue
        pa, pb, f, lo, hi, m = r
        isaret = "*" if lo > 0 or hi < 0 else " "
        print(f"  {ad:28s} fark {f:+.3f}  [{lo:+.3f}, {hi:+.3f}] {isaret}  (varyant AUC {pb:.3f}, ortak {m})")

    # --- 3) hold-out: DEV'de zararsız/zararlı çıkan boyutları at, TEST'te doğrula
    at = [kw["maske"][0] for ad, kw, c, r in satir_ciktilari
          if r and ad.startswith("boyut") and r[2] < 0]
    print("\n=== 3) TEST (hiç dokunulmamış son dilim) ===")
    print(f"  tam model, taban {en:g}: AUC {tabakali(tam, odul, komut, test):.3f}")
    if eski is not None and eski != en:
        v = sonuc.get(eski) or kos(satirlar, komut, odul, a.bosluk, eski)
        print(f"  tam model, taban {eski:g} (mevcut): AUC {tabakali(v, odul, komut, test):.3f}")
    if at:
        c = kos(satirlar, komut, odul, a.bosluk, en, maske=tuple(at))
        r = blok_fark(c, tam, odul, komut, test, a.boot, a.blok, rnd)
        print(f"  DEV'de 'kaldırınca AUC artan' {len(at)} boyut atıldı: {at}")
        if r:
            pa, pb, f, lo, hi, m = r
            print(f"  budanmış AUC {pa:.3f} vs tam {pb:.3f}   fark {f:+.3f} [{lo:+.3f}, {hi:+.3f}]  (ortak {m})")
        else:
            print("  TEST'te ortak kapsam yetersiz.")
    # --- 4) önceden belirlenmiş hipotezler: --grup'ta adı geçen gruplar + z/Δ ayrımı, YALNIZ TEST'te.
    # Hipotezler DEV'deki ablasyondan ÖNCE verilen --grup'tan gelir; sayıları aşağıda açıkça yazılır
    # (çoklu karşılaştırma için: k hipotezde %95 aralıkta ~0.05·k yanlış pozitif beklenir).
    hipotez = []
    for g in filter(None, a.grup.split(";")):
        ad, _, idx = g.partition("=")
        gi = tuple(int(x) for x in idx.split(","))
        hipotez.append((f"GRUP {ad} KALDIR", dict(maske=gi)))
        hipotez.append((f"YALNIZ {ad}", dict(maske=tuple(d for d in canli if d not in gi))))
    if delta_ok:
        hipotez += [("yalnız z (Δ yok)", dict(mod="z")), ("yalnız Δ (z yok)", dict(mod="delta"))]
    if hipotez:
        print(f"\n=== 4) ÖNCEDEN BELİRLENMİŞ HİPOTEZLER, TEST dilimi (k={len(hipotez)}; taban {en:g}) ===")
        print(f"  tam model TEST AUC {tabakali(tam, odul, komut, test):.3f}, kapsam {kapsam(tam, test):.0%}")
        for ad, kw in hipotez:
            c = kos(satirlar, komut, odul, a.bosluk, en, **kw)
            r = blok_fark(tam, c, odul, komut, test, a.boot, a.blok, rnd)
            if r is None:
                print(f"  {ad:28s} (TEST'te ortak kapsam yetersiz)")
                continue
            pa, pb, f, lo, hi, m = r
            isaret = "*" if lo > 0 or hi < 0 else " "
            print(f"  {ad:28s} fark {f:+.3f}  [{lo:+.3f}, {hi:+.3f}] {isaret}  (varyant AUC {pb:.3f}, ortak {m})")
        print("  Yorum: '*' yalnızca DEV'de görülen bir bulgunun TEST'te de aynı yönde çıktığını gösterir;"
              " ACLIK gibi yavaş sensörler zaman vekili olabilir (ayrı bir zaman-vekili kontrolü gerekir).")
    taban_birak()


if __name__ == "__main__":
    main()
