// export_snapshot.js — Yerel Debian (15 dk'da bir çalışır, 12 saatlik tampon gönderir)
import fs from "node:fs";
import path from "node:path";
import { ROOT } from "./veri.js";

function jsonOku(relYol, yedek = null) {
  try {
    return JSON.parse(fs.readFileSync(path.join(ROOT, relYol), "utf8"));
  } catch {
    return yedek;
  }
}

function metinOku(relYol, yedek = "") {
  try {
    return fs.readFileSync(path.join(ROOT, relYol), "utf8");
  } catch {
    return yedek;
  }
}

const simdi = Date.now() / 1000;
const sinirT = simdi - 12 * 3600; // Son 12 saatlik akış tamponu

// Son 12 saatlik journal satırlarını süz
const olaylar = [];
try {
  const satirlar = fs.readFileSync(path.join(ROOT, "journal.jsonl"), "utf8").split("\n");
  for (const s of satirlar) {
    if (!s.trim()) continue;
    try {
      const k = JSON.parse(s);
      if ((k.t || 0) >= sinirT) olaylar.push(k);
    } catch { /* yarım satırı atla */ }
  }
} catch { /* journal yok */ }

const paket = {
  exported_at: Math.floor(simdi),
  olaylar,
  dosyalar: {
    brain: jsonOku("zeka/brain.json", { links: [] }),
    saglik: jsonOku("zeka/saglik.json", null),
    benlik: jsonOku("zeka/benlik.json", null),
    uyku: jsonOku("zeka/uyku.json", { son: {} }),
    uzuv: jsonOku("zeka/uzuv.json", null),
    uzuv_durum: jsonOku("zeka/uzuv_durum.json", null),
    surec: jsonOku("zeka/surec.json", {}),
    damak: jsonOku("zeka/damak.json", {}),
    ag_beyin: jsonOku("zeka/ag_beyin.json", null),
    ag_cevre: jsonOku("zeka/ag_cevre.json", null),
    usb: jsonOku("zeka/usb.json", null),
    nn_usb: jsonOku("zeka/nn_usb.json", null),
    nn_ag: jsonOku("zeka/nn_ag.json", null),
    nn_ana: jsonOku("zeka/nn_ana.json", null),
    komut_tehlike: jsonOku("zeka/komut_tehlike.json", {}),
    degerler: jsonOku("zeka/degerler.json", {}),
    ust_beyn: jsonOku("zeka/ust_beyn.json", {}),
    komut_beyn: jsonOku("zeka/komut_beyn.json", {}),
    asm_ogren: jsonOku("uzuv/asm_ogren.json", {}),
    body: jsonOku("body.json", {}),
    ag_kapsam: jsonOku("ag_kapsam.json", null),
    atolye: jsonOku("world/atolye/.durum.json", {}),
    ders: metinOku("ders.jsonl", ""),
  },
};

const cikti = path.join(ROOT, "pano_snapshot.json");
fs.writeFileSync(cikti, JSON.stringify(paket), "utf8");
console.log(`Tampon hazır (${olaylar.length} olay):`, cikti);
process.exit(0);
