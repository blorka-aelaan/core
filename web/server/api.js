// CORE pano — API (Vite middleware).
// Salt okuma uçları + yönetim: kapı, servis sinyalleri, uzuv etiketi,
// ders toplu düzeltme ve açıkça izin verilen süreç politikası.
import net from "node:net";
import { execFile } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import {
  ROOT, baslat, onYayin, durum, halkaSon, dersOrnekleri,
} from "./veri.js";

const DOOR = { host: "127.0.0.1", port: 5777 };
const kiler = new Set();
let kuruldu = false;

// ---------- kimlik doğrulama ----------
// GÜVENLİK: yazma/yönetim uçları (/manage, /door, /uzuv/etiket, /ders,
// /process-policy)
// kimlik doğrulamasız çalıştığında LAN'daki herkes süreci öldürebiliyor
// (/manage → sudo systemctl kill) ve organizmaya komut yazabiliyordu.
// Çözüm: gizli bir token. Token dosyası 0600 izinle, kullanıcı dizininde
// tutulur ve Vite ortam değişkeniyle sunucuya verilir.
//
// Token YOKSA: sunucu yazma uçlarını TAMAMEN kapatır (fail-closed).
// Böylece yanlışlıkla LAN'a açıldığında bile yazma yok.
const TOKEN_DOSYA = process.env.CORE_API_TOKEN_FILE
  || path.join(process.env.HOME || "/root", ".core", "api_token");
const TOKEN = process.env.CORE_API_TOKEN || "";

function tokenYukle() {
  if (TOKEN) return TOKEN.trim();
  try {
    return fs.readFileSync(TOKEN_DOSYA, "utf8").trim();
  } catch {
    return "";
  }
}

function istekYetkili(req) {
  // Token yoksa HİÇBİR yazma ucu çalışmaz (fail-closed).
  const t = tokenYukle();
  if (!t) return false;
  const hdr = String(req.headers["authorization"] || "");
  const h = hdr.startsWith("Bearer ") ? hdr.slice(7).trim() : "";
  const q = String(req.headers["x-core-token"] || "");
  const gelen = h || q;
  if (!gelen) return false;
  // Sabit-zamanlı karşılaştırma (timing attack koruması).
  const a = Buffer.from(gelen);
  const b = Buffer.from(t);
  if (a.length !== b.length) return false;
  return crypto.timingSafeEqual(a, b);
}

function json(res, kod, veri) {
  res.writeHead(kod, { "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store" });
  res.end(JSON.stringify(veri));
}

function govde(req) {
  return new Promise((resolve) => {
    let t = "";
    req.on("data", (c) => {
      t += c;
      if (t.length > 8192) { req.destroy(); resolve(null); }
    });
    req.on("end", () => {
      try { resolve(JSON.parse(t || "{}")); } catch { resolve(null); }
    });
    req.on("error", () => resolve(null));
  });
}

function calistir(komut, argumanlar, zaman = 15000) {
  return new Promise((resolve) => {
    execFile(komut, argumanlar,
      { cwd: ROOT, timeout: zaman, maxBuffer: 1024 * 1024 },
      (hata, stdout, stderr) => resolve({
        kod: hata ? (hata.code || 1) : 0,
        cikti: (stdout || stderr || String(hata?.message || "")).trim(),
      }));
  });
}

// ---------- servisler (systemd, 4 sn önbellek) ----------
let servisOnbellek = { t: 0, veri: null };
async function servisler() {
  if (servisOnbellek.veri && Date.now() - servisOnbellek.t < 4000) {
    return servisOnbellek.veri;
  }
  const v = {};
  await Promise.all([
    ["organizma", "core.service"],
    ["ag", "core-ag.service"],
  ].map(async ([ad, b]) => {
    const [a, p] = await Promise.all([
      calistir("systemctl", ["is-active", b], 4000),
      calistir("systemctl", ["show", "-p", "MainPID", "--value", b], 4000),
    ]);
    const pid = parseInt(p.cikti, 10) || 0;
    let uptime_s = null;
    if (pid > 0) {
      // ps etimes: süreç başlangıcından bu yana saniye (işletim sistemi
      // hükmü — jurnal döndüğünde birth olayı arşive gider, D.dogum sıfırlanır)
      const e = await calistir("ps", ["-o", "etimes=", "-p", String(pid)], 4000);
      uptime_s = parseInt(e.cikti, 10) || null;
    }
    v[ad] = { aktif: a.cikti === "active", durum: a.cikti || "?",
      pid, uptime_s };
  }));
  servisOnbellek = { t: Date.now(), veri: v };
  return v;
}

async function tamDurum() {
  const d = durum();
  const s = await servisler();
  const saglik = jsonDosya("zeka/saglik.json");
  const benlik = jsonDosya("zeka/benlik.json");
  const kimlik = benlik ? {
    kimlik: benlik.kimlik || {},
    hedefler: benlik.hedefler || {},
    son_karar: benlik.son_karar || null,
    karar_gecmisi: Array.isArray(benlik.karar_gecmisi)
      ? benlik.karar_gecmisi.slice(-20) : [],
  } : null;
  // uptime'i ana sürecin başlangıcından türet (D.dogum jurnal dönüşünde
  // kaybolabilir; sistem hükmü daha güvenilir).
  const up = s.organizma && typeof s.organizma.uptime_s === "number"
    ? s.organizma.uptime_s : null;
  if (up != null && d.canli) d.canli.uptime_s = up;
  return { ...d, servisler: s, organizma: { saglik, benlik: kimlik } };
}

function jsonDosya(relatif, yedek = null) {
  try {
    return JSON.parse(fs.readFileSync(path.join(ROOT, relatif), "utf8"));
  } catch {
    return yedek;
  }
}

const PROCESS_POLICY_PATH = path.join(ROOT, "zeka", "process_guard.json");
const PROCESS_NAME = /^[A-Za-z0-9._-]{1,15}$/;
const PROTECTED_PROCESS_NAMES = new Set([
  "bash", "sh", "dash", "zsh", "fish", "ksh", "csh", "tcsh",
  "python", "python2", "python3", "pypy", "node", "nodejs", "npm",
  "init", "systemd", "sshd", "dbus-daemon", "systemd-journald",
  "kthreadd", "udevd", "networkmanager",
]);

export function processPolicyValidate(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return { hata: "politika nesne olmalı" };
  }
  if (Object.prototype.hasOwnProperty.call(value, "start_allowlist")) {
    return { hata: "shell veya genel komut başlatma allowlist'i desteklenmiyor" };
  }
  if (typeof value.enabled !== "boolean" || !Array.isArray(value.allow_stop)
      || value.allow_stop.length > 20) {
    return { hata: "enabled boolean ve allow_stop en fazla 20 süreç adı olmalı" };
  }
  const names = [];
  for (const name of value.allow_stop) {
    if (typeof name !== "string" || !PROCESS_NAME.test(name)
        || PROTECTED_PROCESS_NAMES.has(name.toLowerCase())) {
      return { hata: "süreç adları 1-15 ASCII karakter olmalı; kabuk ve sistem süreçleri yasak" };
    }
    if (!names.includes(name)) names.push(name);
  }
  const extra = Object.keys(value).filter(
    (key) => key !== "enabled" && key !== "allow_stop",
  );
  if (extra.length) return { hata: "desteklenmeyen alan: " + extra[0] };
  return { politika: { enabled: value.enabled, allow_stop: names } };
}

function processPolicyRead() {
  let raw;
  try {
    raw = fs.readFileSync(PROCESS_POLICY_PATH, "utf8");
  } catch (error) {
    if (error.code === "ENOENT") return { enabled: false, allow_stop: [] };
    throw error;
  }
  let parsed;
  try {
    parsed = JSON.parse(raw);
  } catch {
    throw new Error("süreç politikası JSON olarak okunamadı");
  }
  const result = processPolicyValidate(parsed);
  if (!result.politika) throw new Error(result.hata);
  return result.politika;
}

function processPolicyWrite(policy) {
  fs.mkdirSync(path.dirname(PROCESS_POLICY_PATH), { recursive: true, mode: 0o700 });
  const temporary = PROCESS_POLICY_PATH + "." + process.pid + ".tmp";
  fs.writeFileSync(temporary, JSON.stringify(policy, null, 2) + "\n", {
    encoding: "utf8",
    mode: 0o600,
  });
  fs.renameSync(temporary, PROCESS_POLICY_PATH);
}

// ---------- kapı (door.py TCP protokolü) ----------
export function kapiGonder(zarf) {
  return new Promise((resolve) => {
    const s = net.connect(DOOR, () => s.write(JSON.stringify(zarf) + "\n"));
    let cevap = "";
    let bitti = false;
    let zamanlayici;
    const bitir = (sonuc) => {
      if (bitti) return;
      bitti = true;
      clearTimeout(zamanlayici);
      try { s.destroy(); } catch { /* yoksay */ }
      resolve(sonuc);
    };
    zamanlayici = setTimeout(
      () => bitir({ ok: false, hata: "kapı zaman aşımı" }), 4000,
    );
    s.on("data", (c) => {
      cevap += c;
      if (cevap.includes("\n")) {
        try {
          const durum = JSON.parse(cevap.split("\n", 1)[0]);
          if (durum?.type === "error") {
            bitir({ ok: false, hata: durum.error || "kapı isteği reddetti",
              durum });
          } else {
            bitir({ ok: true, durum });
          }
        } catch {
          bitir({ ok: false, hata: "kapı geçersiz JSON yanıtı verdi",
            cevap: cevap.trim().slice(0, 200) });
        }
      }
    });
    s.on("error", (e) => bitir({ ok: false, hata: e.message }));
    s.on("close", () => bitir({ ok: false,
      hata: cevap.trim() || "kapı kapandı (yanıt yok)" }));
  });
}

export function kapiDogrula(msg) {
  if (typeof msg !== "string" || !msg.trim() || msg.length > 300) return null;
  if (/[\r\n]/.test(msg)) return null;
  if (msg.startsWith("shock:")) {
    const value = msg.slice(6).trim().replace(",", ".");
    if (!/^(?:\d+(?:\.\d*)?|\.\d+)$/.test(value)) return null;
    const n = Number(value);
    if (!Number.isFinite(n) || n < 0 || n > 200) return null;
    return { type: "shock", payload: n };
  }
  if (msg.startsWith("gorev:")) {
    const yol = msg.slice(6).trim();
    if (!/^[A-Za-z0-9._/\- ]{1,200}$/.test(yol)) return null;
    return { type: "gorev", payload: yol };
  }
  if (msg === "ac") return { type: "ac" };
  return { type: "raw", payload: msg.trim() };
}

// ---------- yönetim: temiz yeniden başlatma ----------
const YONETIM = {
  restart_main: {
    arg: ["kill", "-s", "SIGINT", "core-organizma.service"],
    not: "SIGINT → temiz kapanış (beyin+surec+damak kaydı) → systemd "
       + "10 sn içinde geri getirir",
  },
  restart_ag: {
    arg: ["kill", "-s", "SIGTERM", "core-ag.service"],
    not: "SIGTERM → ag döngü sonunda kapanır → systemd geri getirir",
  },
};

// ---------- yetki kontrolü yardımcıları ----------
function yetkiVar(req) {
  return istekYetkili(req);
}

function yetkisiz(res) {
  // Token tanımlı değilse ayrı mesaj ver: kullanıcı nedenini bilsin.
  const t = tokenYukle();
  return json(res, 401, {
    hata: t ? "yetkisiz: geçersiz veya eksik token"
           : "yetkisiz: API token tanımlı değil (yazma uçları kapalı)",
  });
}

// ---------- SSE canlı akış ----------
function sse(res, olay, veri) {
  res.write("event: " + olay + "\n");
  res.write("data: " + JSON.stringify(veri) + "\n\n");
}

function akisBaslat(req, res) {
  res.writeHead(200, { "Content-Type": "text/event-stream",
    "Cache-Control": "no-store", Connection: "keep-alive" });
  res.write("retry: 2000\n\n");
  kiler.add(res);
  const nabiz = setInterval(() => res.write(": nabız\n\n"), 20000);
  req.on("close", () => {
    clearInterval(nabiz);
    kiler.delete(res);
  });
  sse(res, "feed", halkaSon(150));
  tamDurum().then((d) => sse(res, "state", d)).catch(() => {});
}

function yayinla(satirlar) {
  for (const res of kiler) sse(res, "journal", satirlar);
}

async function yayinDurum() {
  if (!kiler.size) return;
  try {
    const d = await tamDurum();
    for (const res of kiler) sse(res, "state", d);
  } catch { /* yoksay */ }
}

export function coreApi() {
  return {
    name: "core-api",
    configureServer(server) {
      if (!kuruldu) {
        baslat();
        onYayin(yayinla);
        setInterval(yayinDurum, 5000);
        kuruldu = true;
      }
      server.middlewares.use("/api", (req, res) => {
        rota(req, res).catch((e) => json(res, 500, { hata: String(e.message || e) }));
      });
    },
  };
}
async function rota(req, res) {
  const url = new URL(req.url || "/", "http://pano");
  const y = url.pathname.replace(/\/$/, "") || "/";
  const mt = req.method || "GET";

  if (mt === "GET" && y === "/state") {
    return json(res, 200, await tamDurum());
  }
  if (mt === "GET" && y === "/health") {
    return json(res, 200, jsonDosya("zeka/saglik.json", { hazir: false }));
  }
  if (mt === "GET" && y === "/identity") {
    const benlik = jsonDosya("zeka/benlik.json");
    return json(res, 200, benlik ? {
      kimlik: benlik.kimlik || {},
      hedefler: benlik.hedefler || {},
      son_karar: benlik.son_karar || null,
      karar_gecmisi: Array.isArray(benlik.karar_gecmisi)
        ? benlik.karar_gecmisi.slice(-20) : [],
    } : {});
  }
  if (mt === "GET" && y === "/feed") {
    const n = Math.min(parseInt(url.searchParams.get("n") || "150", 10), 500);
    return json(res, 200, halkaSon(n));
  }
  if (mt === "GET" && y === "/stream") {
    return akisBaslat(req, res);
  }
  if (mt === "GET" && y === "/ders/acik") {
    const d = durum();
    return json(res, 200, { sayi: d.ders, ornekler: dersOrnekleri(8) });
  }
  if (mt === "GET" && y === "/uzuv/liste") {
    if (!uzuvOnbellek.satirlar || Date.now() - uzuvOnbellek.t > 60000) {
      const r = await calistir("python3",
        ["uzuv.py", "listele", "--json"], 25000);
      try {
        uzuvOnbellek = { t: Date.now(), satirlar: JSON.parse(r.cikti) };
      } catch {
        return json(res, 500,
          { hata: (r.cikti || "listele başarısız").slice(0, 500) });
      }
    }
    return json(res, 200, { satirlar: uzuvOnbellek.satirlar });
  }

  if (mt === "GET" && y === "/process-policy") {
    if (!yetkiVar(req)) return yetkisiz(res);
    return json(res, 200, processPolicyRead());
  }
  if (mt === "POST" && y === "/process-policy") {
    if (!yetkiVar(req)) return yetkisiz(res);
    const b = await govde(req);
    const validated = processPolicyValidate(b);
    if (!validated.politika) return json(res, 400, { hata: validated.hata });
    processPolicyWrite(validated.politika);
    return json(res, 200, { ok: true, ...validated.politika });
  }

  if (mt === "GET" && y === "/door/status") {
    const cevap = await kapiGonder({ type: "status" });
    return json(res, cevap.ok ? 200 : 503, cevap);
  }

  if (mt === "POST" && y === "/door") {
    if (!yetkiVar(req)) return yetkisiz(res);
    const b = await govde(req);
    const zarf = kapiDogrula(b?.msg ?? "");
    if (!zarf) {
      return json(res, 400, { hata: "geçersiz kapı mesajı (boş/uzun/şüpheli)" });
    }
    const cevap = await kapiGonder(zarf);
    return json(res, cevap.ok ? 200 : 503, cevap);
  }

  if (mt === "POST" && y === "/manage") {
    if (!yetkiVar(req)) return yetkisiz(res);
    const b = await govde(req);
    const plan = YONETIM[b?.action ?? ""];
    if (!plan) {
      return json(res, 400, { hata: "bilinmeyen eylem",
        izinli: Object.keys(YONETIM) });
    }
    const r = await calistir("sudo", ["-n", "systemctl", ...plan.arg], 8000);
    servisOnbellek.t = 0;  // önbelleği boşalt
    return json(res, r.kod === 0 ? 200 : 500,
      { ok: r.kod === 0, not: plan.not, cikti: r.cikti.slice(0, 500) });
  }

  if (mt === "GET" && y === "/asm/durum") {
    // Assembly öğrenme durumu (uzuv/asm_ogren.json) — salt okuma.
    const p = path.join(ROOT, "uzuv", "asm_ogren.json");
    try {
      const veri = JSON.parse(fs.readFileSync(p, "utf8"));
      const bagil = veri.bagil || {};
      const primler = veri.primitives || veri.primler || {};
      const gecis = veri.gecmis || veri.history || [];
      const son = gecis.slice(-20);
      const cozulen = son.filter((g) => g.cozuldu).length;
      const ortDeneme = cozulen
        ? son.filter((g) => g.cozuldu).reduce((s, g) => s + g.deneme, 0) / cozulen
        : 0;
      const toplamPrim = Object.values(primler).reduce(
        (s, v) => s + (Array.isArray(v) ? v.length : 0), 0);
      let toplamBasarisiz = 0;
      for (const ctx of Object.values(veri.failures || {})) {
        if (Array.isArray(ctx)) toplamBasarisiz += ctx.length;
      }
      return json(res, 200, {
        toplam_gorev: veri.total_tasks ?? veri.toplam_gorev ?? 0,
        maks_seviye: veri.max_level ?? veri.maks_seviye ?? 1,
        primtik: toplamPrim,
        basarisiz: toplamBasarisiz,
        baglam: Object.keys(bagil).length,
        son_20: {
          cozulme_orani: son.length ? cozulen / son.length : 0,
          ort_deneme: ortDeneme,
        },
      });
    } catch {
      return json(res, 200, {
        toplam_gorev: 0,
        maks_seviye: 1,
        primtik: 0,
        basarisiz: 0,
        baglam: 0,
        son_20: { cozulme_orani: 0, ort_deneme: 0 },
      });
    }
  }

  if (mt === "GET" && y === "/komut-beyn") {
    // Komut beyni durumu (zeka/komut_beyn.json) — salt okuma.
    const p = path.join(ROOT, "zeka", "komut_beyn.json");
    try {
      const veri = JSON.parse(fs.readFileSync(p, "utf8"));
      return json(res, 200, {
        toplam_komut: veri.toplam_komut || Object.keys(veri.komut_skorlari || {}).length,
        komut_skorlari: veri.komut_skorlari ?? {},
        epsilon: veri.epsilon ?? 0.1,
        toplam_secim: veri.toplam_secim ?? 0,
        basarili_secim: veri.basarili_secim ?? 0,
        basarisiz_secim: veri.basarisiz_secim ?? 0,
        basari_orani: veri.basari_orani ?? 0,
        kategori_sayilari: veri.kategori_sayilari ?? {},
        zaman: veri.zaman ?? 0,
      });
    } catch {
      return json(res, 200, {
        toplam_komut: 0,
        komut_skorlari: {},
        epsilon: 0.1,
        toplam_secim: 0,
        basarili_secim: 0,
        basarisiz_secim: 0,
        basari_orani: 0,
        kategori_sayilari: {},
        zaman: 0,
      });
    }
  }

  if (mt === "GET" && y === "/kod-durum") {
    if (!yetkiVar(req)) return yetkisiz(res);
    // journal.jsonl'deki kod_duzenle / kod_duzenle_gerialindi kayıtlarını oku
    const p = path.join(ROOT, "journal.jsonl");
    let kayitlar = [];
    try {
      const satirlar = fs.readFileSync(p, "utf8").split("\n");
      for (const s of satirlar) {
        if (!s.trim()) continue;
        try {
          const k = JSON.parse(s);
          if (k.kind === "kod_duzenle" || k.kind === "kod_duzenle_gerialindi") {
            kayitlar.push({
              t: k.t,
              kind: k.kind,
              dosya: k.dosya,
              onceki_bayt: k.onceki_bayt,
              yeni_bayt: k.yeni_bayt,
              mesaj: k.mesaj || (k.kind === "kod_duzenle_gerialindi" ? "gerçekleştirildi" : "başarılı"),
              hata: k.hata || null,
            });
          }
        } catch { /* yoksay */ }
      }
    } catch { /* journal yok */ }
    // en yeni 30, yeni→eski sıralı
    kayitlar.sort((a, b) => b.t - a.t);
    return json(res, 200, { kayitlar: kayitlar.slice(0, 30) });
  }

  if (mt === "POST" && y === "/asm/ogren") {
    if (!yetkiVar(req)) return yetkisiz(res);
    const b = await govde(req);
    const dakika = Math.min(Math.max(parseFloat(b?.dakika || "1"), 0.1), 600);
    // İşlem süresi = dakika + 30 sn buffer, en az 15 dakika (SIGTERM riskini azaltır).
    const timeoutMs = Math.max(dakika * 60000 + 30000, 900000);
    const r = await calistir("python3", ["uzuv/asm_ogren.py", "--dakika", String(dakika)], timeoutMs);
    let mesaj = r.cikti.slice(0, 3000);
    if (r.kod !== 0 && r.cikti && /signal|SIGTERM|SIGKILL|timed out/i.test(r.cikti)) {
      mesaj = "zaman aşımı: işlem " + dakika + " dakikada tamamlanamadı.";
    }
    return json(res, r.kod === 0 ? 200 : 500, {
      ok: r.kod === 0,
      dakika,
      cikti: mesaj,
    });
  }

  if (mt === "POST" && y === "/uzuv/etiket") {
    if (!yetkiVar(req)) return yetkisiz(res);
    const b = await govde(req);
    const metin = (b?.metin || "").trim();
    if (!/^[A-Za-z0-9._\-*]+\s+\S+\s+\|sinif=(govde|guvenli|bilinmeyen|tehlikeli)$/
        .test(metin)) {
      return json(res, 400, {
        hata: 'biçim: "comm exe |sinif=guvenli|govde|bilinmeyen|tehlikeli"',
      });
    }
    const r = await calistir("python3", ["uzuv.py", "etiketle", metin]);
    return json(res, r.kod === 0 ? 200 : 500,
      { ok: r.kod === 0, cikti: r.cikti.slice(0, 1000) });
  }

  if (mt === "POST" && y === "/ders") {
    if (!yetkiVar(req)) return yetkisiz(res);
    const b = await govde(req);
    const hedef = (b?.hedef || "").trim();
    const dogrusu = (b?.dogrusu || "").trim();
    if (!/^[A-Za-z0-9_]{1,40}$/.test(hedef)
        || !dogrusu
        || !dogrusu.split(",").every((s) => /^cmd:[a-z0-9._\-]{1,30}$/.test(s))) {
      return json(res, 400, {
        hata: "biçim: hedef=PAKET_SOR, dogrusu=cmd:wc,cmd:head",
      });
    }
    const kod = "import sys; import ders; print(ders.toplu("
      + "sys.argv[1], sys.argv[2]))";
    const r = await calistir("python3", ["-c", kod, hedef, dogrusu]);
    return json(res, r.kod === 0 ? 200 : 500,
      { ok: r.kod === 0, islenen: r.cikti.trim(), hedef, dogrusu });
  }

  return json(res, 404, { hata: "bilinmeyen uç", yol: y });
}

let uzuvOnbellek = { t: 0, satirlar: null };

