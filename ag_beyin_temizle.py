#!/usr/bin/env python3
"""ag_beyin_temizle.py — şişmiş pasif trafik kayıtlarını normalleştirilmiş anahtarlarda birleştirir.

Kullanım (core/ dizininde, servis DURDURULMUŞKEN):
    python3 ag_beyin_temizle.py zeka/ag_beyin.json          # önce kuru çalıştırma
    python3 ag_beyin_temizle.py zeka/ag_beyin.json --yaz     # yedek alıp yazar
Gerçek cihaz kayıtlarına (IP anahtarlı) dokunmaz.
"""
import json, shutil, sys, time
from pathlib import Path

def norm(port, diger):
    try:
        return "*" if int(port) >= 32768 and int(diger) < 32768 else port
    except ValueError:
        return port

def main():
    yol = Path(sys.argv[1]); yaz = "--yaz" in sys.argv
    veri = json.loads(yol.read_text(encoding="utf-8"))
    dev = veri.get("devices", {})
    yeni, trafik_once = {}, 0
    for k, v in dev.items():
        if v.get("kaynak") != "pasif_gozlem":
            yeni[k] = v; continue
        trafik_once += 1
        lp, rp = str(v.get("local_port", "?")), str(v.get("remote_port", "?"))
        nk = "%s:%s:%s:%s" % (v.get("protocol", "tcp"), norm(lp, rp),
                              v.get("remote_ip", "?"), norm(rp, lp))
        if nk in yeni:
            h = yeni[nk]
            h["gorulenme_sayisi"] = int(h.get("gorulenme_sayisi", 0)) + int(v.get("gorulenme_sayisi", 0))
            h["bytes_sent"] = int(h.get("bytes_sent", 0)) + int(v.get("bytes_sent", 0))
            h["bytes_recv"] = int(h.get("bytes_recv", 0)) + int(v.get("bytes_recv", 0))
            h["ilk_gorunme"] = min(h.get("ilk_gorunme", 0) or 0, v.get("ilk_gorunme", 0) or 0)
            h["son_gorunme"] = max(h.get("son_gorunme", 0) or 0, v.get("son_gorunme", 0) or 0)
        else:
            v = dict(v); v["key"] = nk
            if norm(rp, lp) == "*": v["remote_port"] = "*"
            if norm(lp, rp) == "*": v["local_port"] = "*"
            yeni[nk] = v
    trafik_sonra = sum(1 for v in yeni.values() if v.get("kaynak") == "pasif_gozlem")
    print("devices: %d -> %d | pasif trafik: %d -> %d" % (len(dev), len(yeni), trafik_once, trafik_sonra))
    if yaz:
        yedek = yol.with_name(yol.name + ".yedek-%d" % int(time.time()))
        shutil.copy2(yol, yedek)
        veri["devices"] = yeni
        tmp = yol.with_name(yol.name + ".tmp")
        tmp.write_text(json.dumps(veri, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        tmp.replace(yol)
        print("yazıldı; yedek:", yedek)
    else:
        print("(kuru çalıştırma; yazmak için --yaz)")

if __name__ == "__main__":
    main()
