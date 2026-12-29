import { useEffect, useState } from "react";
import { getLanguage, t } from "./i18n.js";

// API token'ı sunucu tarafında vite.config.js → define ile enjekte edilir.
// Yazma uçları (post) bu token'ı "Authorization: Bearer" başlığıyla gönderir.
const TOKEN = (typeof __CORE_TOKEN__ !== "undefined") ? __CORE_TOKEN__ : "";

function tokenBasliklari() {
  return TOKEN ? { "Authorization": "Bearer " + TOKEN } : {};
}

// ---------- yardımcılar ----------
export async function al(yol, secenek) {
  const r = await fetch("/api" + yol, secenek);
  return r.json();
}
export async function post(yol, govde) {
  return al(yol, { method: "POST",
    headers: { "Content-Type": "application/json", ...tokenBasliklari() },
    body: JSON.stringify(govde) });
}
export function yuzde(x) { return Math.round((x || 0) * 1000) / 10; }

export function sure(sn) {
  if (sn == null) return "—";
  const g = Math.floor(sn / 86400), s = Math.floor((sn % 86400) / 3600),
    dk = Math.floor((sn % 3600) / 60), s2 = Math.floor(sn % 60);
  if (g) return g + t("g") + " " + s + t("sa");
  if (s) return s + t("sa") + " " + dk + t("dk");
  if (dk) return dk + t("dk") + " " + s2 + t("sn");
  return s2 + t("sn");
}

export function saat(timestamp) {
  if (!timestamp || timestamp < 1000000000) return "—";
  return new Date(timestamp * 1000).toLocaleTimeString(
    getLanguage() === "en" ? "en-US" : "tr-TR", { hour12: false },
  );
}

export function onceki(timestamp) {
  if (!timestamp) return "—";
  const sn = Math.max(0, Date.now() / 1000 - timestamp);
  if (sn < 90) return Math.round(sn) + " " + t("sn önce");
  if (sn < 5400) return Math.round(sn / 60) + " " + t("dk önce");
  if (sn < 172800) return Math.round(sn / 3600) + " " + t("sa önce");
  return Math.round(sn / 86400) + " " + t("gün önce");
}

export function Cubuk({ etiket, deger, maks, renk, sag }) {
  const o = maks ? Math.max(0, Math.min(100, (deger / maks) * 100)) : 0;
  return (
    <div className="cubuk">
      <div className="et"><span>{etiket}</span><span>{sag}</span></div>
      <div className="ray">
        <div className="dolgu" style={{ width: o + "%", background: renk }} />
      </div>
    </div>
  );
}

export function Spark({ ad, seri, renk }) {
  if (!seri || seri.length < 2) {
    return <div className="spark-bas"><span>{ad}</span><span>{t("veri yok")}</span></div>;
  }
  const vler = seri.map(([, v]) => v);
  const min = Math.min(...vler), max = Math.max(...vler);
  const ar = (max - min) || 1, n = vler.length;
  const yol = vler.map((v, i) =>
    `${(i / (n - 1)) * 100},${100 - ((v - min) / ar) * 100}`).join(" ");
  return (
    <div>
      <div className="spark-bas">
        <span>{ad}</span><span>{min.toFixed(1)} … {max.toFixed(1)}</span>
      </div>
      <svg className="spark" viewBox="0 0 100 100" preserveAspectRatio="none">
        <polyline points={yol} fill="none" stroke={renk} strokeWidth="1.5"
          vectorEffect="non-scaling-stroke" />
      </svg>
    </div>
  );
}

// ---------- vital ----------
export function Vital({ d }) {
  if (!d) {
    return <div className="kart"><h2>{t("Vital")}</h2>
      <div className="not11 soluk">{t("yükleniyor…")}</div></div>;
  }
  const c = d.canli, a = c.act || {};
  const e = a.E ?? 0, h = a.H ?? 0, s = c.sikilma ?? 0;
  const b = c.beden || {};
  const u = c.usb || {};
  const m = c.mood || {};
  return (
    <div className="kart">
      <h2>{t("Vital")}<span className="yan">
        {c.uyariyor ? t("yaşıyor") : t("sessiz")}</span></h2>
      <div className="istat">
        <div><div className="sayi">{sure(c.uptime_s)}</div>
          <div className="alt">{t("ÇALIŞMA SÜRESİ")}</div></div>
        <div><div className="sayi">{a.E ?? "—"}</div>
          <div className="alt">{t("ENERJİ")}</div></div>
        <div><div className="sayi">{a.H ?? "—"}</div>
          <div className="alt">{t("AÇLIK")}</div></div>
        <div><div className="sayi">{a.R ?? "—"}</div>
          <div className="alt">{t("SON ÖDÜL")}</div></div>
        {a.R_dis != null && (
          <div><div className="sayi">{a.R_dis > 0 ? "+" : ""}{a.R_dis}</div>
            <div className="alt">{t("Dış Geri")}</div></div>
        )}
        <div><div className="sayi">{s.toFixed(2)}</div>
          <div className="alt">{t("SIKILMA (S)")}</div></div>
      </div>
      <Cubuk etiket={t("enerji")} deger={e} maks={450}
        renk={e < 30 ? "var(--kirmizi)" : "var(--yesil)"}
        sag={e + " / 450"} />
      <Cubuk etiket={t("açlık")} deger={h} maks={100} renk="var(--turuncu)"
        sag={h + " / 100"} />
      <Cubuk etiket={t("sıkılma")} deger={s} maks={1}
        renk={s >= 0.66 ? "var(--kirmizi)" : "var(--mor)"}
        sag={s.toFixed(2)} />
      {b.disk_yuzde != null && b.bellek_yuzde != null && (
        <>
          <div className="not11 soluk">
            {t("insan")}: {b.insan_var ? t("var") : t("yok")} ·
            {t("sistem")}: {b.sistem_saati ? Math.round(b.sistem_saati) + "s" : "—"} ·
            {t("disk")}: {b.disk_yuzde}% ·
            {t("bellek")}: {b.bellek_yuzde}%
          </div>
          <Cubuk etiket={t("disk")} deger={b.disk_yuzde} maks={100}
            renk={b.disk_yuzde > 80 ? "var(--kirmizi)" : "var(--yesil)"}
            sag={b.disk_yuzde + " %"} />
          <Cubuk etiket={t("bellek")} deger={b.bellek_yuzde} maks={100}
            renk={b.bellek_yuzde > 80 ? "var(--kirmizi)" : "var(--yesil)"}
            sag={b.bellek_yuzde + " %"} />
        </>
      )}
      {u.cihaz_sayisi != null && (
        <>
          <div className="not11 soluk">
            {t("usb cihaz")}: {u.cihaz_sayisi} · {t("usb node")}: {u.node_sayisi}
          </div>
        </>
      )}
      {m.dominant != null && (
        <>
          <div className="not11 soluk">
            {t("ruh")}: {m.dominant} ·
            {t("mutluluk")}: {Math.round(m.mutluluk * 100)}% ·
            {t("korku")}: {Math.round(m.korku * 100)}% ·
            {t("güven")}: {Math.round(m.guven * 100)}% ·
            {t("merak")}: {Math.round(m.merak * 100)}%
          </div>
          <Cubuk etiket={t("mutluluk")} deger={Math.round(m.mutluluk * 100)} maks={100}
            renk="var(--yesil)"
            sag={Math.round(m.mutluluk * 100) + " %"} />
          <Cubuk etiket={t("korku")} deger={Math.round(m.korku * 100)} maks={100}
            renk={m.korku > 0.6 ? "var(--kirmizi)" : "var(--mor)"}
            sag={Math.round(m.korku * 100) + " %"} />
          <Cubuk etiket={t("güven")} deger={Math.round(m.guven * 100)} maks={100}
            renk="var(--mavi)"
            sag={Math.round(m.guven * 100) + " %"} />
          <Cubuk etiket={t("merak")} deger={Math.round(m.merak * 100)} maks={100}
            renk="var(--turuncu)"
            sag={Math.round(m.merak * 100) + " %"} />
        </>
      )}
      {/* Yaşam deneyimi ve bilgelik */}
      {c.yasam != null && (
        <>
          <div className="not11 soluk" style={{ marginTop: 8, borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: 8 }}>
            <div style={{ fontWeight: 'bold', marginBottom: 4 }}>{t("Yaşam Deneyimi")}</div>
            <div style={{ fontSize: '0.85rem', marginBottom: 2 }}>
              {t("yaş")}: {c.yasam.yas} · {t("bilgelik")}: {Math.round(c.yasam.bilgelik * 100)}% ·
              {t("deneyim")}: {c.yasam.deneyim_sayisi} ·
              {t("hedef başarı")}: {Math.round(c.yasam.hedef_basari_orani * 100)}%
            </div>
            <Cubuk etiket={t("bilgelik")} deger={Math.round(c.yasam.bilgelik * 100)} maks={100}
              renk="var(--mavi)"
              sag={Math.round(c.yasam.bilgelik * 100) + " %"} />
            <Cubuk etiket={t("yaşam isteği")} deger={Math.round((c.mood?.yasam_istegi ?? 0) * 100)} maks={100}
              renk="var(--yesil)"
              sag={Math.round((c.mood?.yasam_istegi ?? 0) * 100) + " %"} />
          </div>
        </>
      )}
      {/* Değer Profili */}
      {c.degerProfili && Object.keys(c.degerProfili).length > 0 && (
        <>
            <div className="not11 soluk" style={{ marginTop: 8, borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: 8 }}>
              <div style={{ fontWeight: 'bold', marginBottom: 4 }}>{t("Değer Profili")}</div>
              {Object.entries(c.degerProfili).map(([k, v]) => (
                <div key={k} style={{ fontSize: '0.85rem', marginBottom: 2, display: 'flex', justifyContent: 'space-between' }}>
                  <span>{k}</span>
                  <span>{Math.round(v * 100)}%</span>
                </div>
              ))}
              {Object.entries(c.degerProfili).map(([k, v]) => (
                <Cubuk key={k} etiket={k} deger={Math.round(v * 100)} maks={100}
                  renk="var(--mavi)"
                  sag={Math.round(v * 100) + " %"} />
              ))}
            </div>
        </>
      )}
      {(c.nn_usb || c.nn_ag || c.nn_ana) && (
        <div className="not11 soluk" style={{ marginTop: 8, borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: 8 }}>
          <div style={{ fontWeight: 'bold', marginBottom: 4 }}>{t("NÖRAL BEYİNLER")}</div>
          {c.nn_usb && (
            <div style={{ fontSize: '0.85rem', marginBottom: 2 }}>
              USB Beyn: katmanlar [{c.nn_usb.katmanlar?.join(',')}] · lr: {c.nn_usb.lr} · MSE: {(c.nn_usb.son_mse ?? 0).toFixed(4)} · öğrenme: {c.nn_usb.öğrenme_sayısı ?? 0}
            </div>
          )}
          {c.nn_ag && (
            <div style={{ fontSize: '0.85rem', marginBottom: 2 }}>
              Ağ Beyn: katmanlar [{c.nn_ag.katmanlar?.join(',')}] · lr: {c.nn_ag.lr} · MSE: {(c.nn_ag.son_mse ?? 0).toFixed(4)} · öğrenme: {c.nn_ag.öğrenme_sayısı ?? 0}
            </div>
          )}
          {c.nn_ana && (
            <div style={{ fontSize: '0.85rem', marginBottom: 2 }}>
              Ana Beyn: katmanlar [{c.nn_ana.katmanlar?.join(',')}] · lr: {c.nn_ana.lr} · MSE: {(c.nn_ana.son_mse ?? 0).toFixed(4)} · öğrenme: {c.nn_ana.öğrenme_sayısı ?? 0}
            </div>
          )}
        </div>
      )}
      <div className="not11 soluk">
        {t("son eylem")} ({saat(a.t)}): <b>{a.action}</b> —
        {" "}{String(a.obs || "").slice(0, 90)}
      </div>
      <div className="not11 soluk">
        {t("son nabız:")} {c.son_act_s ?? "—"} {t("sn önce")}
        {c.ticks_s ? ` · ${t("tik")} ≈ ${c.ticks_s} ${t("sn")}` : ""}
        {d.beyin?.baglanti ? ` · ${t("beyin")}: ${d.beyin.baglanti} ${t("bağlantı")}` : ""}
      </div>
      {(d.hatalar || []).filter(h => h.tur === "tekrar_basarısızlık").length > 0 && (
        <div className="not11 hata" style={{ marginTop: 6 }}>
          ⚠ {(d.hatalar || []).filter(h => h.tur === "tekrar_basarısızlık").length}
          {t("tekrarlayan başarisizlik (son 20 hata)")}
        </div>
      )}
    </div>
  );
}

export function Organizma({ d }) {
  const saglik = d?.organizma?.saglik;
  const benlik = d?.organizma?.benlik;
  const karar = benlik?.son_karar;

  if (!saglik) {
    return (
      <div className="kart">
        <h2>{t("Organizma durumu")}</h2>
        <div className="not11 soluk">{t("ilk sağlık nabzı bekleniyor")}</div>
      </div>
    );
  }

  const modul = saglik.moduller || {};
  const zaman = Number(saglik.zaman);
  const guncelleme = Number.isFinite(zaman)
    ? new Date(zaman * 1000).toLocaleTimeString(
      getLanguage() === "en" ? "en-US" : "tr-TR",
    ) : "—";
  const modulEtiketleri = Object.entries(modul);
  const alternatifler = Array.isArray(karar?.alternatifler)
    ? karar.alternatifler.slice(0, 4) : [];

  return (
    <div className="kart">
      <h2>{t("Organizma durumu")}
        <span className="yan">{t("nabız")} {guncelleme}</span>
      </h2>
      <div className="istat">
        <div><div className="sayi">{saglik.tik ?? "—"}</div>
          <div className="alt">{t("SON TİK")}</div></div>
        <div><div className="sayi">{saglik.son_eylem || "—"}</div>
          <div className="alt">{t("SON EYLEM")}</div></div>
        <div><div className="sayi">{saglik.tekrar_sayaci ?? 0}</div>
          <div className="alt">{t("EYLEM TEKRARI")}</div></div>
        <div><div className="sayi">{saglik.agir_is || t("boş")}</div>
          <div className="alt">{t("AĞIR İŞ")}</div></div>
      </div>
      <div className="chips">
        {modulEtiketleri.map(([ad, aktif]) => (
          <span key={ad} className={"rozet " + (aktif ? "ok" : "uyari")}>
            {ad}: {aktif ? t("hazır") : t("yok")}
          </span>
        ))}
      </div>
      {karar && (
        <div className="not11 soluk">
          {t("son karar:")} {karar.eylem || karar.komut || "—"} ·
          {t("güven")} {Number.isFinite(karar.guven)
            ? `${Math.round(karar.guven * 100)}%` : "—"} ·
          {karar.basarili ? ` ${t("başarılı")}` : ` ${t("sonuçsuz")}`}
          {alternatifler.length > 0 && (
            <div style={{ marginTop: 4 }}>
              {t("alternatifler:")} {alternatifler.map((a) =>
                `${a.eylem} (${a.puan})`).join(" · ")}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export function Evren({ d }) {
  const world = d?.evren;
  if (!world) {
    return (
      <div className="kart">
        <h2>{t("Evren")}</h2>
        <div className="not11 soluk">{t("henüz çevre gözlemi yok")}</div>
      </div>
    );
  }
  const local = world.local || {};
  const internet = world.internet || [];
  return (
    <div className="kart">
      <h2>{t("Evren")}
        <span className="yan">{t("ev: bu bilgisayar · dış dünya: internet")}</span>
      </h2>
      <div className="chips">
        <span className="rozet">{world.tokens?.[0] || t("yerel gözlem")}</span>
        <span className="rozet">
          CPU {local.cpu ?? "?"} · {t("disk")} {local.disk || "?"} · {t("bellek")}
          {" "}{local.memory || "?"} · {t("arayüz")} {local.interfaces || "?"}
        </span>
      </div>
      <div className="not11 soluk" style={{ marginTop: 6 }}>
        {t("Dış gözlem:")} {!world.internet_enabled
          ? t("kapalı (izin listesi yapılandırılmamış)")
          : internet.length
            ? internet.map((site) => site.status
              ? `${site.host}: HTTP ${site.status}`
              : `${site.host}: erişilemedi (${site.error || "bekleniyor"})`)
              .join(" · ")
            : t("izinli adreslerden yanıt bekleniyor")}
      </div>
      <div className="not11 soluk">
        {t("Yalnızca HTTPS yanıt başlıkları okunur; gövde içeriği okunmaz veya öğrenme belleğine yazılmaz. Son gözlem")} {saat(world.t)}.
      </div>
    </div>
  );
}

export function YerelSurec({ d }) {
  const surec = d?.surec;
  const sample = surec?.son;
  if (!surec || !sample) {
    return (
      <div className="kart">
        <h2>{t("Bilgisayar işleyişi")}</h2>
        <div className="not11 soluk">
          {t("yerel süreç gözlemi bekleniyor")}
          {surec?.ornek ? ` · ${surec.ornek} ${t("örnek kaydedildi")}` : ""}
        </div>
      </div>
    );
  }
  const processes = sample.surecler || [];
  const profiles = Object.keys(surec.profiller || {}).length;
  return (
    <div className="kart">
      <h2>{t("Bilgisayar işleyişi")}
        <span className="yan">{surec.ornek} {t("örnek")} · {profiles} {t("öğrenilen süreç profili")}</span>
      </h2>
      <div className="chips">
        <span className="rozet">
          {t("süreç")} {sample.surec_sayisi ?? "?"} · {t("tür")} {sample.surec_turu ?? "?"}
        </span>
        <span className="rozet">
          CPU {sample.cpu_yuzde == null ? t("ölçülüyor") : `${sample.cpu_yuzde}%`}
          {" · "}{t("bellek")} {sample.bellek_yuzde == null
            ? "?" : `${sample.bellek_yuzde}%`}
        </span>
        <span className="rozet">
          {t("çalışan")} {sample.calisan ?? "?"} · {t("bekleyen")} {sample.bekleyen ?? "?"}
        </span>
      </div>
      <div className="not11 soluk" style={{ marginTop: 6 }}>
        {t("Örneklenen yerel süreçlerin CPU ve bellek örüntüleri zaman içinde öğrenilir; PID ve komut satırı saklanmaz.")}
      </div>
      {processes.length > 0 && (
        <div className="liste">
          {processes.slice(0, 8).map((process) => (
            <div className="satir" key={process.ad}>
              <b>{process.ad}</b>
              <span>
                {process.adet} {t("süreç")} · CPU {process.cpu_yuzde == null
                  ? "—" : `${process.cpu_yuzde}%`}
                {" · "}{((process.bellek_kb || 0) / 1024).toFixed(1)} MB
              </span>
            </div>
          ))}
        </div>
      )}
      <div className="not11 soluk">
        {t("Son örnek:")} {saat(sample.t)}
        {sample.yeni?.length ? ` · ${t("yeni:")} ${sample.yeni.slice(0, 4).join(", ")}` : ""}
        {sample.eksik?.length ? ` · ${t("kayıp:")} ${sample.eksik.slice(0, 4).join(", ")}` : ""}
      </div>
    </div>
  );
}

export function SurecPolitikasi() {
  const [enabled, setEnabled] = useState(false);
  const [savedEnabled, setSavedEnabled] = useState(false);
  const [names, setNames] = useState("");
  const [loaded, setLoaded] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let active = true;
    al("/process-policy", { headers: tokenBasliklari() })
      .then((result) => {
        if (!active) return;
        if (result?.hata) {
          setNotice(`${t("HATA")}: ${result.hata}`);
          return;
        }
        const allowStop = Array.isArray(result?.allow_stop)
          ? result.allow_stop : [];
        setNames(allowStop.join(", "));
        setEnabled(result?.enabled === true);
        setSavedEnabled(result?.enabled === true);
        setLoaded(true);
      })
      .catch((error) => {
        if (active) setNotice(`${t("HATA")}: ${error?.message || error}`);
      });
    return () => { active = false; };
  }, []);

  async function save() {
    const allow_stop = names.split(",").map((name) => name.trim()).filter(Boolean);
    if (enabled && !savedEnabled
        && !window.confirm(t("Seçilen süreçler baskı eşiğinde SIGTERM ile durdurulabilir. Etkinleştirilsin mi?"))) {
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      const result = await post("/process-policy", { enabled, allow_stop });
      if (!result?.ok) {
        setNotice(`${t("HATA")}: ${result?.hata || t("politika kaydedilemedi")}`);
        return;
      }
      setSavedEnabled(result.enabled === true);
      setNotice(t("Süreç politikası kaydedildi."));
    } catch (error) {
      setNotice(`${t("HATA")}: ${error?.message || error}`);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="kart">
      <h2>{t("Süreç baskı politikası")}
        <span className="yan">{enabled ? t("etkin") : t("kapalı")}</span>
      </h2>
      <div className="not11 soluk">
        {t("/proc/comm süreç adlarını (1-15 ASCII karakter) virgülle yaz.")}
      </div>
      <div className="satir" style={{ marginTop: 6 }}>
        <input value={names} onChange={(event) => setNames(event.target.value)}
          placeholder={t("örn. firefox, gedit")} disabled={!loaded || busy}
          aria-label={t("Durdurulmasına izin verilen süreç adları")} />
      </div>
      <label className="not11" style={{ display: "flex", gap: 7, alignItems: "center" }}>
        <input type="checkbox" checked={enabled}
          onChange={(event) => setEnabled(event.target.checked)}
          disabled={!loaded || busy} style={{ width: "auto" }} />
        {t("Otomatik nazik durdurmayı etkinleştir")}
      </label>
      <div className="satir" style={{ marginTop: 7 }}>
        <button className="dgm" onClick={save} disabled={!loaded || busy}>
          {busy ? t("kaydediliyor…") : t("politikayı kaydet")}
        </button>
      </div>
      <div className="not11 soluk">
        {t("RAM ≥%90 olduğunda veya sistem CPU’su 5 dk boyunca %100 olduğunda, en çok kaynak kullanan izinli süreçlerden en fazla biri için SIGTERM gönderilir; aynı kullanıcıyla sınırlıdır. Sudo, SIGKILL ve süreç başlatma yoktur. Başlangıçta kapalıdır; portalı yalnızca güvendiğin VLAN’dan erişilebilir tut.")}
      </div>
      {notice && <div className={"not11 " + (/^(HATA|ERROR)/.test(notice) ? "hata" : "ok")}>
        {notice}
      </div>}
    </div>
  );
}

// ---------- öğrenme / komut kullanımı ----------
export function Kullan({ d }) {
  if (!d || !d.kullan) {
    return (<div className="kart"><h2>{t("Öğrenme — komut kullanımı")}</h2>
      <div className="not11 soluk">{t("yükleniyor…")}</div></div>);
  }
  const k = d.kullan;
  const komutHelp = d.komut_help || {};
  const komutCiktilari = d.komut_ciktilari || {};
  const testSatirlari = Object.entries(komutCiktilari).map(([anahtar, v]) => {
    const [hedef, eskiKomut] = anahtar.split("|");
    const komut = v.komut || eskiKomut || anahtar;
    return {
      anahtar,
      komut,
      hedef: v.hedef || hedef || "—",
      help: komutHelp[komut] || null,
      test: v,
    };
  });
  const testEdilenler = new Set(testSatirlari.map((s) => s.komut));
  const helpSatirlari = Object.entries(komutHelp)
    .filter(([komut]) => !testEdilenler.has(komut))
    .map(([komut, help]) => ({
      anahtar: `help:${komut}`,
      komut,
      hedef: "—",
      help,
      test: null,
    }));
  const komutSatirlari = [...testSatirlari, ...helpSatirlari]
    .map((satir, sira) => ({
      ...satir,
      siralama: Math.max(
        Number(satir.test?.t) || Number(satir.test?.deneme) || 0,
        Number(satir.help?.t) || 0,
        sira / 1_000_000,
      ),
    }))
    .sort((a, b) => b.siralama - a.siralama)
    .slice(0, 10);
  return (
    <div className="kart">
      <h2>{t("Öğrenme — komut kullanımı")}
        <span className="yan">{k.n} {t("deneme")} · %{yuzde(k.oran)}</span></h2>
      <div className="istat">
        <div><div className="sayi">%{yuzde(k.oran)}</div>
          <div className="alt">{t("BAŞARI (tümü)")}</div></div>
        <div><div className="sayi">%{yuzde(k.zincir?.baslatilan
          ? k.zincir.ok / k.zincir.baslatilan
          : k?.zincir_oran)}</div>
          <div className="alt">{t("ZİNCİR TAMAM")}</div></div>
        <div><div className="sayi">{k.zincir?.ilerleme ?? "—"}</div>
          <div className="alt">{t("ARA VERİ ADIMI")}</div></div>
        <div><div className="sayi">{d.birak?.n ?? "—"}</div>
          <div className="alt">{t("İNKÂR (bırak)")}</div></div>
      </div>
      {["1", "2", "3"].map((x) => {
        const v = k.deneme?.[x];
        if (!v) return null;
        const renk = x === "1" ? "var(--yesil)"
          : x === "2" ? "var(--sari)" : "var(--kirmizi)";
        return <Cubuk key={x}
          etiket={`${t("deneme")} ${x === "3" ? "3+" : x}`}
          deger={v.ok} maks={v.n} renk={renk}
          sag={`${v.ok}/${v.n} · %${yuzde(v.n ? v.ok / v.n : 0)}`} />;
      })}
      <table>
        <thead>
          <tr><th>{t("hedef tipi")}</th><th className="sag">{t("deneme")}</th>
            <th className="sag">{t("doğru")}</th></tr>
        </thead>
        <tbody>
          {(k.hedefler || []).map((h) => (
            <tr key={h.tip}>
              <td>{h.tip}</td>
              <td className="sag">{h.n}</td>
              <td className="sag">%{yuzde(h.baslatilan
                ? h.ok / h.baslatilan : h.n ? h.ok / h.n : 0)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="not11 soluk" style={{ marginTop: 4 }}>
        {t("zincir hedefleri (SUREC_SAY, DOSYA_SAY): deneme 1 veri üretim adımıdır, sayılamaz — oran = tamamlanan / başlatılan")}
      </div>
      {(k.son || []).length > 0 && (
        <div className="not11 soluk" style={{ marginTop: 6 }}>
          {t("son denemeler:")} {(k.son || []).slice(0, 4)
            .map((s) => `${s.komut}${s.dogru ? " ✓" : " ✗"}`).join(" · ")}
        </div>
      )}
      {d.birak?.n > 0 && (
        <div className="not11 soluk">
          {t("bırak dağılımı:")} {Object.entries(d.birak.deneme)
            .map(([z, n]) => `${t("deneme")}${z}=${n}`).join(" · ")}
        </div>
      )}
      {(komutSatirlari.length > 0) && (
        <>
          <div className="not11 soluk" style={{ marginTop: 8 }}>
            {t("son 10 komut keşfi ve denemesi")} · {Object.keys(komutHelp).length}
            {t("help öğrenildi")} · {testSatirlari.length} {t("komut/hedef denemesi")}
          </div>
          <table style={{ marginTop: 4 }}>
            <thead>
              <tr><th>{t("komut")}</th><th>{t("help / tür")}</th><th>{t("hedef")}</th>
                <th>{t("test")}</th><th>{t("sonuç / çıktı")}</th></tr>
            </thead>
            <tbody>
              {komutSatirlari.map(({ anahtar, komut, hedef, help, test }) => (
                  <tr key={anahtar}>
                    <td>{komut}</td>
                    <td title={help?.ikinci_satir || ""}>
                      {help
                        ? `${help.tip || "?"}: ${help.aciklama || ""}`
                        : t("help kaydı yok")}
                    </td>
                    <td>{hedef}</td>
                    <td>{test
                      ? `${test.dogru === true ? t("başarılı") : test.dogru === false ? t("başarısız") : t("sonuç belirsiz")} · #${test.deneme ?? "—"}`
                      : t("henüz cmd testi yok")}</td>
                    <td style={{ fontSize: 11, maxWidth: 260,
                      whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>
                      {test
                        ? String(test.obs || t("(boş çıktı)")).slice(0, 180)
                        : "—"}
                    </td>
                  </tr>
              ))}
            </tbody>
          </table>
          <div className="not11 soluk" style={{ marginTop: 4 }}>
            {t("help satırları öğrenilen açıklamaları; cmd satırları komutun hedefte gerçekten denenmesini ve doğrulama çıktısını gösterir.")}
          </div>
        </>
      )}
    </div>
  );
}

// ---------- beyin ----------
export function Beyin({ d }) {
  const b = d.beyin, s = d.seriler;
  const guclu = b.guclu || [];

  // Eylem türlerine göre grupla
  const gruplara = {};
  guclu.forEach((g) => {
    const act = g.action;
    let tur;
    if (act === "eat") tur = "ye";
    else if (act === "rest") tur = "dinlen";
    else if (act === "wander") tur = "gezin";
    else if (act.startsWith("cmd:")) tur = "komut";
    else if (act.startsWith("help:")) tur = "help";
    else if (act.startsWith("explore:")) tur = "keşif";
    else if (act.startsWith("go:")) tur = "git";
    else if (act.startsWith("read:")) tur = "oku";
    else if (act.startsWith("console")) tur = "konsol";
    else tur = "diğer";
    if (!gruplara[tur]) gruplara[tur] = [];
    gruplara[tur].push(g);
  });

  // Komut eylemlerini ayrı göster (en güçlü 12)
  const komutBaglantilari = guclu
    .filter((g) => g.action.startsWith("cmd:"))
    .sort((a, b) => b.w - a.w)
    .slice(0, 12);

  return (
    <div className="kart">
      <h2>{t("Beyin")}<span className="yan">{b.baglanti} {t("bağlantı")}</span></h2>
      <Spark ad={t("sıkılma (S) — son ~150 learn")} seri={s.S} renk="#b18cff" />
      <Spark ad={`${t("enerji")} (E)`} seri={s.E} renk="#3ddc84" />
      <Spark ad={`${t("ödül")} (R)`} seri={s.R} renk="#4ea1ff" />

      {/* Eylem türü dağılımı */}
      <div className="istat" style={{ marginTop: 8 }}>
        {Object.entries(gruplara).map(([tur, liste]) => (
          <div key={tur} style={{ display: "inline-block", marginRight: 12 }}>
            <div className="sayi" style={{ fontSize: 14 }}>
              {liste.length}
            </div>
            <div className="alt" style={{ fontSize: 10 }}>{t(tur)}</div>
          </div>
        ))}
      </div>

      {/* Komut bağlantıları (hangi stim hangi komutu çağırır) */}
      {komutBaglantilari.length > 0 && (
        <>
          <div className="not11 soluk" style={{ marginTop: 8 }}>
            {t("komut bağlantıları (stim → cmd:)")}
          </div>
          <table style={{ marginTop: 4 }}>
            <thead>
              <tr><th>{t("uyaran (stim)")}</th><th className="sag">{t("komut")}</th>
                <th className="sag">{t("w")}</th></tr>
            </thead>
            <tbody>
              {komutBaglantilari.map((g, i) => (
                <tr key={i}>
                  <td><span className="kisa" title={g.stim}>{g.stim}</span></td>
                  <td className="sag">{g.action}</td>
                  <td className="sag">{g.w}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="not11 soluk" style={{ marginTop: 4 }}>
            {t("komut bağlantıları: organizma hangi durumda hangi komutu çağırmayı öğreniyor.")}
          </div>
        </>
      )}

      {/* Genel en güçlü bağlantılar */}
      <div className="not11 soluk" style={{ marginTop: 8 }}>
        {t("genel en güçlü bağlantılar")}
      </div>
      <table style={{ marginTop: 4 }}>
        <thead><tr><th>{t("uyaran → eylem")}</th><th className="sag">{t("w")}</th></tr></thead>
        <tbody>
          {guclu.slice(0, 8).map((g, i) => (
            <tr key={i}>
              <td><span className="kisa" title={g.stim}>{g.stim}</span>
                {" → "}<b>{g.action}</b></td>
              <td className="sag">{g.w}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
// ---------- uyku ----------
export function Uyku({ d }) {
  const olaylar = d.uyku || [];
  const hatlar = Object.entries(d.uyku_durum || {});
  return (
    <div className="kart">
      <h2>{t("Uyku (konsolidasyon)")}
        <span className="yan">{olaylar.length} {t("son uyku")}</span></h2>
      <table>
        <thead><tr><th>{t("hat")}</th><th className="sag">{t("veri")}</th>
          <th className="sag">{t("süre")}</th><th className="sag">{t("durum")}</th></tr></thead>
        <tbody>
          {olaylar.map((o, i) => (
            <tr key={i}>
              <td><b>{o.ad}</b> <span className="not11 soluk">{saat(o.t)}</span></td>
              <td className="sag">{o.veri ?? "—"}</td>
              <td className="sag">{o.sure != null ? o.sure + " " + t("sn") : "…"}</td>
              <td className="sag">
                {o.kod == null
                  ? <span className="rozet uyari">{t("uyuyor")}</span>
                  : o.kod === 0
                    ? <span className="rozet ok">
                        {t("tamam")}{o.ornek != null ? ` · ${o.ornek} ${t("örnek")}` : ""}</span>
                    : <span className="rozet kotu">{t("hata")} {o.kod}</span>}
              </td>
            </tr>
          ))}
          {!olaylar.length && (
            <tr><td colSpan={4} className="not11 soluk">
              {t("henüz uyku yok (jurnalde)")}</td></tr>)}
        </tbody>
      </table>
      <div className="not11 soluk" style={{ marginTop: 8 }}>
        {t("model tazeliği:")}
        {hatlar.map(([ad, v]) => (
          <span key={ad} className="rozet"
            style={{ marginLeft: 5 }}
            title={`${t("son")}: ${new Date(v.t * 1000).toLocaleString(getLanguage() === "en" ? "en-US" : "tr-TR")}`}>
            {ad}: {onceki(v.t)}
          </span>
        ))}
        {!hatlar.length && " —"}
      </div>
    </div>
  );
}
// ---------- uzuv (Faz 2 süreç beyini + insan etiketi) ----------
export function Uzuv({ d }) {
  const [satirlar, setSatirlar] = useState(null);
  const [not, setNot] = useState(null);
  const m = d.uzuv.model, du = d.uzuv.durum;
  const toplam = m?.toplam || {};

  async function yukle() {
    setSatirlar(t("yükleniyor…"));
    const r = await al("/uzuv/liste");
    if (r.satirlar) setSatirlar(r.satirlar);
    else { setSatirlar([]); setNot(r.hata || r.metin || t("listelenemedi")); }
  }
  async function etiketle(comm, exe, sinif) {
    const metin = `${comm} ${exe} |sinif=${sinif}`;
    try {
      const r = await post("/uzuv/etiket", { metin });
      setNot(r.ok
        ? `${t("yazıldı:")} ${metin} → ${t("uyku yeniden eğitecek")}`
        : `${t("HATA")}: ${r.cikti || r.hata || "?"}`);
      if (r.ok) yukle();
    } catch (err) {
      setNot(`${t("HATA")}: ${err?.message || err}`);
    }
  }

  return (
    <div className="kart">
      <h2>{t("Uzuv (süreç beyini — Faz 2)")}
        <span className="yan">
          {du ? `${t("durum")}: ${du.siniflar?.guvenli ?? "?"} ${t("güvenli")} / `
            + `${du.siniflar?.govde ?? "?"} ${t("gövde")}` : t("durum yok")}
        </span>
      </h2>
      <div className="istat">
        <div><div className="sayi">{m?.ornek ?? "—"}</div>
          <div className="alt">{t("MODEL ÖRNEĞİ")}</div></div>
        <div><div className="sayi">{toplam.guvenli ?? 0}</div>
          <div className="alt">{t("GÜVENLİ")}</div></div>
        <div><div className="sayi">{toplam.govde ?? 0}</div>
          <div className="alt">{t("GÖVDE")}</div></div>
        <div><div className="sayi">{toplam.bilinmeyen ?? 0}</div>
          <div className="alt">{t("BİLİNMEYEN")}</div></div>
        <div><div className="sayi"
          style={{ color: (du?.tehlikeli || 0) > 0 ? "var(--kirmizi)" : undefined }}>
          {du?.tehlikeli ?? 0}</div>
          <div className="alt">{t("TEHLİKELİ")}</div></div>
      </div>
      <div className="satir">
        <button className="dgm" onClick={yukle}>
          {t("bilinmeyenleri listele")}
        </button>
        <span className="not11 soluk">
          {t("insan etiketi → uyku anında yeniden eğitir (damga)")}
        </span>
      </div>
      {satirlar === t("yükleniyor…") && <div className="not11 soluk">{satirlar}</div>}
      {Array.isArray(satirlar) && (
        satirlar.length === 0
          ? <div className="not11 ok">{t("bilinmeyen yok — hepsi etiketli/düşünmüş")}</div>
          : <table>
              <thead><tr><th>comm</th><th>exe</th><th>{t("tahmin")}</th>
                <th className="sag">{t("etiket")}</th></tr></thead>
              <tbody>
                {(satirlar || []).slice(0, 30).map((s, i) => (
                  <tr key={i}>
                    <td><b>{s.comm}</b></td>
                    <td><span className="kisa" title={s.exe}>{s.exe}</span></td>
                    <td><span className="rozet">{s.tahmin}</span></td>
                    <td className="sag">
                      <button className="dgm tiny"
                        onClick={() => etiketle(s.comm, s.exe, "guvenli")}>
                        {t("güvenli")}</button>{" "}
                      <button className="dgm tiny tehlike"
                        onClick={() => etiketle(s.comm, s.exe, "tehlikeli")}>
                        {t("tehlikeli")}</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
      )}
      {not && <div className={"not11 " + (/^(HATA|ERROR)/.test(not) ? "hata" : "ok")}>
        {not}</div>}
    </div>
  );
}

// ---------- ders (insan düzeltme defteri) ----------
export function Ders({ d }) {
  const [ornek, setOrnek] = useState([]);
  const [hedef, setHedef] = useState("");
  const [dogrusu, setDogrusu] = useState("");
  const [not, setNot] = useState(null);
  const s = d.ders;

  async function yukle() {
    const r = await al("/ders/acik");
    setOrnek(r.ornekler || []);
  }
  useEffect(() => { yukle(); }, []);

  async function gonder(e) {
    e.preventDefault();
    try {
      const r = await post("/ders", { hedef, dogrusu });
      setNot(r.ok
        ? `${t("işlendi")}: ${hedef} → ${dogrusu} (${r.islenen} ${t("satır işaretlendi")})`
        : `${t("HATA")}: ${r.hata || r.cikti || "?"}`);
      if (r.ok) { setHedef(""); setDogrusu(""); yukle(); }
    } catch (err) {
      setNot(`${t("HATA")}: ${err?.message || err}`);
    }
  }

  return (
    <div className="kart">
      <h2>{t("Ders (insan düzeltme defteri)")}
        <span className="yan">{t("öğretmen hiyerarşisinde insan en üstte")}</span></h2>
      <div className="istat">
        <div><div className="sayi">{s.acik}</div><div className="alt">{t("AÇIK SATIR")}</div></div>
        <div><div className="sayi">{s.bekleyen}</div><div className="alt">{t("İŞLENMEYİ BEKLİYOR")}</div></div>
        <div><div className="sayi">{s.islenmis}</div><div className="alt">{t("İŞLENDİ")}</div></div>
        <div><div className="sayi">{s.toplam}</div><div className="alt">{t("TOPLAM")}</div></div>
      </div>
      <form onSubmit={gonder}>
        <div className="satir">
          <input placeholder={t("hedef: PAKET_SOR")} value={hedef}
            onChange={(e) => setHedef(e.target.value)} />
          <input placeholder={t("doğrusu: cmd:dpkg,cmd:grep")} value={dogrusu}
            onChange={(e) => setDogrusu(e.target.value)} />
          <button className="dgm" type="submit">{t("toplu düzelt")}</button>
        </div>
      </form>
      <div className="not11 soluk">
        {t("açık satırların TÜMÜNE yazılır; organizma 20 tikte bir okur, beyne işler ve |ok=1 ile boşa alır.")}
      </div>
      {not && <div className={"not11 " + (/^(HATA|ERROR)/.test(not) ? "hata" : "ok")}>
        {not}</div>}
      {ornek.length > 0 && <pre className="kutu">{ornek.join("\n")}</pre>}
      {d.ders_islem.length > 0 && (
        <div className="not11 soluk">
          son işlemler: {d.ders_islem.slice(0, 3).map((i) =>
            i.kind === "ders_uygulandi"
              ? `${i.hedef}: ${i.yanlis} → ${i.dogrusu}`
              : `${i.hedef} RED (${i.not_})`).join(" · ")}
        </div>
      )}
    </div>
  );
}
// ---------- kapı (yönetim) ----------
export function Kapi() {
  const [shock, setShock] = useState("50");
  const [gorev, setGorev] = useState("");
  const [serbest, setSerbest] = useState("");
  const [cevap, setCevap] = useState(null);
  const [yukleniyor, setYukleniyor] = useState(false);
  const [kapidurum, setKapidurum] = useState(null);
  const [kapiHata, setKapiHata] = useState(null);

  useEffect(() => {
    let mounted = true;
    async function durumYenile() {
      if (document.visibilityState === "hidden") return;
      try {
        const r = await al("/door/status");
        if (!mounted) return;
        if (r.ok) {
          setKapidurum(r.durum?.payload || null);
          setKapiHata(null);
        } else {
          setKapidurum(null);
          setKapiHata(r.hata || t("kapı yanıt vermedi"));
        }
      } catch (e) {
        if (!mounted) return;
        setKapidurum(null);
        setKapiHata(String(e));
      }
    }
    durumYenile();
    document.addEventListener("visibilitychange", durumYenile);
    const timer = window.setInterval(durumYenile, 30000);
    return () => {
      mounted = false;
      document.removeEventListener("visibilitychange", durumYenile);
      window.clearInterval(timer);
    };
  }, []);

  async function gonder(msg) {
    setYukleniyor(true);
    setCevap(null);
    try {
      const r = await post("/door", { msg });
      setCevap(r);
    } catch (e) {
      setCevap({ ok: false, hata: String(e) });
    } finally {
      setYukleniyor(false);
    }
  }

  return (
    <div className="kart">
      <h2>{t("Kapı (yönetim — TCP 5777)")}
        <span className={"rozet " + (kapidurum ? "ok" : "kotu")}>
          {kapidurum ? t("bağlı") : t("kapalı")}
        </span></h2>
      {kapidurum ? (
        <div className="not11 soluk">
          {t("tik")} {kapidurum.ticks ?? "—"} · {t("enerji")} {kapidurum.energy ?? "—"} ·
          {" "}{t("açlık")} {kapidurum.hunger ?? "—"} ·
          {" "}{t("son eylem")} {kapidurum.last ?? "—"}
        </div>
      ) : (
        <div className="not11 hata">{kapiHata || t("kapı durumu alınıyor…")}</div>
      )}
      <div className="satir">
        <input type="number" min="0" max="200" step="any"
          style={{ maxWidth: 90 }} value={shock}
          onChange={(e) => setShock(e.target.value)} placeholder={t("şok")} />
        <button className="dgm tehlike" disabled={yukleniyor}
          onClick={() => gonder("shock:" + shock)}>
          {yukleniyor ? "…" : t("şok ver")}</button>
        <input value={gorev} onChange={(e) => setGorev(e.target.value)}
          placeholder={t("gorev: /klasor/yolu")} />
        <button className="dgm" disabled={yukleniyor || !gorev.trim()}
          onClick={() => gonder("gorev:" + gorev)}>
          {t("görev ver")}</button>
      </div>
      <div className="satir">
        <input value={serbest} onChange={(e) => setSerbest(e.target.value)}
          placeholder={t("serbest kapı tokası (door_inbox + kıvılcım)")}
          onKeyDown={(e) => {
            if (e.key === "Enter" && serbest.trim()) {
              gonder(serbest.trim());
              setSerbest("");
            }
          }} />
        <button className="dgm" disabled={yukleniyor} onClick={() => {
          if (serbest.trim()) { gonder(serbest.trim()); setSerbest(""); }
        }}>{t("çal")}</button>
        <button className="dgm" disabled={yukleniyor} onClick={() => gonder("ac")}>
          {t("kutu açtır")}</button>
      </div>
      <div className="not11 soluk">
        {t("şok: enerji sınavı (güvenlik beyini karar verir) · görev: klasör misyonu · ac: bir kutu açtır (damak ölçümü)")}
      </div>
      {cevap && (
        <div className={"not11 " + (cevap.ok ? "ok" : "hata")}>
          {cevap.ok
            ? "✓ " + (typeof cevap.durum === "object" ? JSON.stringify(cevap.durum) : cevap.durum || cevap.cevap || t("cevap yok"))
            : "✗ " + (cevap.hata || t("bilinmeyen hata"))}
        </div>
      )}
    </div>
  );
}

// ---------- atölye (Sahne 0-2: merak + araç-kompozisyonu) ----------
export function Atolye({ d }) {
  const a = d?.atolye;
  if (!a) return null;
  const islemler = Object.entries(a.islem || {})
    .sort((x, y) => y[1] - x[1]);
  return (
    <div className="kart">
      <h2>{t("Atölye")}<span className="yan">
        {a.arac ? `${a.arac} araç · ${a.kuvvet} kuvvet`
          : t("araç yok")}</span></h2>
      <div className="istat">
        <div><div className="sayi">{a.nesne}</div>
          <div className="alt">{t("NESNE")}</div></div>
        <div><div className="sayi" style={{ color: a.bozuk ? "var(--kirmizi)" : undefined }}>
          {a.bozuk}</div>
          <div className="alt">{t("BOZUK")}</div></div>
        <div><div className="sayi" style={{ color: a.arac ? "var(--mor)" : undefined }}>
          {a.arac}</div>
          <div className="alt">{t("ARAÇ")}</div></div>
        <div><div className="sayi">{a.merak_n}</div>
          <div className="alt">{t("MERAK OLAYI")}</div></div>
        <div><div className="sayi">{a.merak_odul}</div>
          <div className="alt">{t("ÖZ ÖDÜL TOPLAMI")}</div></div>
      </div>
      <Cubuk etiket={t("dünya sağlığı")} deger={(a.saglik || 0) * 100} maks={100}
        renk={a.saglik > 0.7 ? "var(--yesil)"
          : a.saglik > 0.4 ? "var(--sari)" : "var(--kirmizi)"}
        sag={yuzde(a.saglik) + "%"} />
      <Spark ad={t("sağlık serisi (merak olayları)")} seri={a.seri} renk="var(--yesil)" />
      {islemler.length > 0 && (
        <div className="chips" style={{ marginTop: 6 }}>
          {islemler.map(([is, n]) => (
            <span key={is} className="chip acik">{is} ×{n}</span>
          ))}
        </div>
      )}
      <div className="akis-kisa">
        {(a.son || []).map((m, i) => (
          <div key={i} className="satir-olay k-merak">
            <span className="saat">{saat(m.t)}</span>
            <span className="tur">{m.islem}</span>
            <span className="metin">
              sürpriz {m.surpriz} → merak {m.odul} · sağlık {m.saglik}
              {m.obs ? ` · ${String(m.obs).slice(0, 60)}` : ""}
            </span>
          </div>
        ))}
        {!(a.son || []).length &&
          <div className="not11 soluk">{t("merak olayı yok")}</div>}
      </div>
    </div>
  );
}

// ---------- ağ keşfi (AG_TARA / BENI_TARA) ----------
export function Ag({ d }) {
  if (!d || !d.ag) return null;
  const a = d.ag, k = a.kapsam;
  const b = d.ag_beyin;
  const procedureTraining = b?.procedure_training || {};
  const cihazTurleri = {
    tv: "TV / medya oynatıcı",
    mobile: "telefon / tablet",
    yazici: "yazıcı",
    pc: "bilgisayar",
    ag_cihazi: "ağ cihazı",
    iot: "akıllı ev / IoT",
    sbc: "tek kart bilgisayar",
  };
  const tanidiklikEtiketleri = {
    tanidik: "tanıdık",
    gozlemde: "gözlemde",
    supheli: "şüpheli",
  };
  const renk = (o) => (o > 0.8 ? "var(--yesil)"
    : o > 0.5 ? "var(--sari)" : "var(--kirmizi)");
  return (
    <div className="kart">
      <h2>{t("Ağ keşfi")}
        <span className="yan">
          {a.toplam.n
            ? `${yuzde(a.toplam.oran)}% · ${a.toplam.n} ${t("deneme")}`
            : t("kanıt yok")}
        </span>
      </h2>
      {getLanguage() === "en" && (
        <div className="not11 soluk">
          Detailed network-discovery notes remain in Turkish.
        </div>
      )}
      <div className="not11 soluk">
        Başarı oranı yalnızca hedefe uygun ağ komutlarını içerir
        (nmap, ping, ip, traceroute, ss, curl).
      </div>
      <div className="chips">
        <span className={"rozet " + (k ? (k.acik ? "ok" : "kotu") : "uyari")}>
          kapsam {k ? (k.acik ? "açık" : "kapalı") : "?"}
        </span>
        <span className={"rozet " + (k?.ben_tarama ? "ok" : "kotu")}>
          ben_tarama {k?.ben_tarama ? "açık" : "kapalı"}
        </span>
        {k?.ben_http_port ? (
          <span className="rozet">http :{k.ben_http_port}</span>
        ) : null}
        {(k?.izin_aglari || []).map((x) => (
          <span key={x} className="rozet">{x}</span>
        ))}
        {a.duraklama > 0 && (
          <span className="rozet uyari">⚠ duraklama {a.duraklama}</span>
        )}
      </div>
      {a.kapi.length > 0 ? a.kapi.map((v) => (
        <Cubuk key={v.komut} etiket={v.komut}
          deger={v.ok} maks={v.n} renk={renk(v.oran)}
          sag={`${v.ok}/${v.n} · %${yuzde(v.oran)}${v.duraklama
            ? ` · ⚠${v.duraklama}` : ""}`} />
      )) : <div className="not11 soluk">AG/BENI denemesi yok</div>}
      {a.hedef.length > 0 && (
        <div className="chips" style={{ marginTop: 6 }}>
          {a.hedef.map((h) => (
            <span key={h.tip} className="chip">
              {h.tip}: {h.ok}/{h.n} (%{yuzde(h.oran)})
            </span>
          ))}
        </div>
      )}
      <div className="akis-kisa">
        {a.son.length > 0 ? (
          <div key="son"
            className={"satir-olay " + (a.son[0].duraklama ? "k-duraklama" : "k-kullan")}>
            <span className="saat">{saat(a.son[0].t)}</span>
            <span className="tur">{a.son[0].komut || "?"}</span>
            <span className="metin">
              {a.son[0].duraklama
                ? `${a.son[0].hedef} 3'te takıldı (deneme ${a.son[0].deneme}) — ölü kapı adayı`
                : `${a.son[0].hedef} ${a.son[0].dogru ? "✓" : "✗"} · deneme ${a.son[0].deneme}`}
              {a.son[0].calisti === false ? " · çalıştırılmadı" : ""}
              {a.son[0].obs ? ` · ${String(a.son[0].obs).slice(0, 90)}` : ""}
            </span>
          </div>
        ) : <div className="not11 soluk">deneme yok</div>}
      </div>
      {(a.diger || []).length > 0 && (
        <>
          <div className="not11 soluk" style={{ marginTop: 8 }}>
            Ağ hedefinde denenmiş, ağ kapısı olmayan komutlar — ağ oranına
            katılmaz
          </div>
          <div className="chips">
            {a.diger.map((v) => (
              <span key={v.komut} className="chip">
                {v.komut}: {v.ok}/{v.n} (%{yuzde(v.oran)})
              </span>
            ))}
          </div>
          {(a.sonDiger || []).map((m, i) => (
            <div key={i} className="not11 soluk">
              {m.komut} ({m.hedef}) — {m.calisti !== true
                ? "bu hedefin ağ haritasında yok; çalıştırılmadı, çıktı oluşmadı"
                : m.obs || "eski günlük kaydında sonuç özeti yok"}
            </div>
          ))}
        </>
      )}
      <h3 style={{ marginTop: 12 }}>Öğrenen yerel envanter</h3>
      {b ? (
        <>
          <div className="chips">
            <span className="rozet">
              son 24 saatte {b.schedule.attempts_in_24h}/
              {b.schedule.limit_per_24h} tarama denemesi
            </span>
            <span className="rozet">
              cihaz {b.online_count} çevrimiçi / son {Math.min(b.device_count, 20)} gösteriliyor ({b.device_count} toplam)
            </span>
            <span className="rozet">
              sonraki tarama {sure(b.schedule.next_in_seconds)}
            </span>
            {b.last_scan && (
              <span className={"rozet " + (b.last_scan.ok ? "ok" : "uyari")}>
                son deneme {saat(b.last_scan.t)}
                {b.last_scan.probe ? ` · seçilen: ${b.last_scan.probe}` : ""}
                {Number.isFinite(b.last_scan.probe_reward)
                  ? ` · yeni kanıt ödülü ${b.last_scan.probe_reward}` : ""}
                {!b.last_scan.ok && b.last_scan.reason
                  ? ` · ${b.last_scan.reason}` : ""}
              </span>
            )}
          </div>
          {Object.keys(b.probe_learning || {}).length > 0 && (
            <div className="soluk">
              Keşif yöntemi seçimi, her yöntemin geçmişte getirdiği yeni
              cihaz/port/servis kanıtlarına göre öğreniliyor:
              {" "}{Object.entries(b.probe_learning).map(([name, stats]) => (
                `${name} ${stats.attempts} deneme · ödül ${stats.reward_total}`
              )).join(" | ")}
            </div>
          )}
          {b.procedure_training && (
            <div className="soluk">
              Uyku ağ eğitimi: {procedureTraining.examples_seen || 0} tarama örneği
              {" · "}{Object.keys(procedureTraining.actions || {}).length} prosedür
              {" · "}{Object.keys(procedureTraining.ports || {}).length} port eşleşmesi
              {procedureTraining.trained_at
                ? ` · son eğitim ${saat(procedureTraining.trained_at)}` : ""}
              {Object.keys(procedureTraining.actions || {}).length > 0 && (
                <div>
                  {Object.entries(procedureTraining.actions).map(([name, stats]) => (
                    `${name} ${stats.verified || 0}/${stats.attempts || 0} doğrulandı`
                    + ` · başarılı ${stats.successes || 0}`
                    + ` · ort. kanıt ${Number(stats.mean_reward || 0).toFixed(2)}`
                    + (stats.commands_seen?.length
                      ? ` · komut ${stats.commands_seen.join(", ")}` : "")
                    + (stats.tasks_seen?.length
                      ? ` · hedef ${stats.tasks_seen.join(", ")}` : "")
                  )).join(" | ")}
                </div>
              )}
              {procedureTraining.policy_note && (
                <div>{procedureTraining.policy_note}</div>
              )}
            </div>
          )}
          {Object.keys(b.skills || {}).length > 0 && (
            <div className="soluk">
              Beceri doğrulaması:
              {" "}{Object.entries(b.skills).map(([name, skill]) => (
                `${name} ${skill.successes || 0}/${skill.attempts || 0} `
                + `(%${Math.round((skill.confidence || 0) * 100)})`
              )).join(" · ")}
            </div>
          )}
          {b.social_learning?.enabled && (
            <div className="soluk">
              Yerel sosyal öğrenme açık · kimlik {b.social_learning.instance_id}
              {" · "}eşler {(b.social_learning.peers || []).join(", ") || "yok"}
              {" · "}alınan kanıt {b.social_learning.reports_received || 0}
            </div>
          )}
          {b.devices.length ? b.devices.slice(0, 20).map((device) => (
            <div className="not11" key={device.ip} style={{ marginTop: 8 }}>
              <strong>{device.ip}</strong>
              {device.hostname && (
                <span> · {device.hostname}</span>
              )}
              <span className="soluk">
                {" · "}{device.online ? "yanıt verdi" : "son taramada görülmedi"}
                {" · "}{device.seen_count} gözlem
              </span>
              {(device.device_type || device.familiarity) && (
                <div className="chips">
                  {device.device_type && (
                    <span className="chip">
                      Olası tür: {cihazTurleri[device.device_type] || device.device_type}
                      {" · "}eşleşme skoru {Math.round(device.device_type_confidence * 100)}%
                      {device.device_type_observation_days >= 2
                        ? ` · günler arası tutarlılık ${Math.round(
                          device.device_type_stability * 100,
                        )}%` : ""}
                    </span>
                  )}
                  {device.familiarity && (
                    <span className="chip">
                      {tanidiklikEtiketleri[device.familiarity] || device.familiarity}
                      {device.familiarity === "tanidik"
                        ? ` · ${device.familiarity_days} ayrı gün / `
                          + `${device.familiarity_span_days}+ günlük dönem`
                        : ` · ${device.familiarity_days}/3 ayrı gün · `
                          + `${device.familiarity_span_days}/7 gün`}
                    </span>
                  )}
                </div>
              )}
              {device.familiarity && (
                <div className="soluk">
                  Tanıdık etiketi aynı ağ kimliğinin en az 3 ayrı günde ve 7+ güne
                  yayılarak görülmesini belirtir; güvenlik veya erişim onayı değildir.
                </div>
              )}
              {device.services.length > 0 && (
                <div className="chips">
                  {device.services.map((service) => (
                    <span className="chip" key={service.type}>
                      {service.type}{service.instance
                        ? ` · ${service.instance}` : ""}
                    </span>
                  ))}
                </div>
              )}
              {device.hints.length > 0 && (
                <div className="chips">
                  {device.hints.map((hint) => (
                    <span className="chip" key={hint}>olası: {hint}</span>
                  ))}
                </div>
              )}
              {device.ports.length > 0 ? device.ports.map((port) => (
                <div className="soluk" key={port.port}>
                  {port.port} · {port.name}: {port.purpose}
                  {" · "}{port.seen_count} gözlem
                </div>
              )) : <div className="soluk">bilinen açık TCP portu yok</div>}
              <div className="soluk">{device.classification_note}</div>
            </div>
          )) : (
            <div className="not11 soluk">
              Henüz ağ cihazı gözlemi yok; ilk sınırlı yerel keşif bekleniyor.
            </div>
          )}
          {b.devices.length > 20 && (
            <div className="not11 soluk" style={{ marginTop: 6 }}>
              {b.devices.length - 20} daha eski cihaz gizlendi (son 20 gösteriliyor).
            </div>
          )}
          <details style={{ marginTop: 8 }}>
            <summary>Ağ araçları ve port bilgisi belleği</summary>
            <div className="not11 soluk">
              Beyin komut anlamlarını, sonuçlarını ve kanıt sınırlarını öğrenir.
              Her prosedürün otomatik/isteğe bağlı/yüksek maliyetli durumu aşağıda
              görünür. Metasploit modülleri otonom ağ beyni kapsamı dışındadır.
            </div>
            {b.tools.map((tool) => (
              <div className="soluk" key={tool.tool + tool.usage}>
                <strong>{tool.tool}</strong>
                {tool.usage ? ` · ${tool.usage}` : ""}
                {" — "}{tool.purpose}
                {" · "}{tool.mode}
              {tool.learned_help && (
                <div>
                  Yerel yardım ({tool.learned_from}):{" "}
                  {tool.learned_help.join(" · ")}
                </div>
              )}
              {tool.reveals?.length > 0 && (
                <div>Gösterir: {tool.reveals.map((x) => x.replaceAll("_", " ")).join(", ")}</div>
              )}
              {tool.limitations?.length > 0 && (
                <div>Sınırları: {tool.limitations.map((x) => x.replaceAll("_", " ")).join(", ")}</div>
              )}
            </div>
            ))}
            {Object.keys(b.reference_learning || {}).length > 0 && (
            <div className="soluk">
              Yerel servis dosyaları:
              {" "}{Object.entries(b.reference_learning).map(([file, info]) => (
                `${file} (${info.entries_learned || 0} yeni ad)`
              )).join(" · ")}
            </div>
            )}
            <h4>Port sözlüğü</h4>
            <div className="not11 soluk">
              Port ve servis adları kanıttır, kesin kimlik ya da güvenlik hükmü
              değildir. Bilinmeyen portlar da gözlemlenebilir; gözlem sayısı ve
              servis adları ayrı tutulur.
            </div>
            {b.port_knowledge.map((port) => (
              <div className="soluk" key={port.port}>
                <strong>{port.port} · {port.name}</strong>
                {" — "}{port.purpose}
                {port.reference_names?.length
                  ? ` · yerel dosya adları: ${port.reference_names.join(", ")}` : ""}
                {port.observed_service_names?.length
                  ? ` · gözlenen servis adları: ${port.observed_service_names.join(", ")}` : ""}
                {port.risk_note
                  && port.risk_note !== "Port/protokol bilgisi tek basina acik, guvenlik acigi veya dusmanlik kaniti degildir."
                  ? ` · dikkat: ${port.risk_note}` : ""}
              </div>
            ))}
            {Object.keys(b.protocol_knowledge || {}).length > 0 && (
              <>
                <h4>Protokol ve kanıt sınırları</h4>
                {Object.entries(b.protocol_knowledge).map(([name, info]) => (
                  <div className="soluk" key={name}>
                    <strong>{name}</strong> — {info.purpose}
                    {" · "}{info.procedure}
                    {" · Sınır: "}{info.limitation}
                  </div>
                ))}
              </>
            )}
            {Object.keys(procedureTraining.ports || {}).length > 0 && (
              <>
                <h4>Uyku eğitiminde öğrenilen port gözlemleri</h4>
                {Object.entries(procedureTraining.ports).map(([port, info]) => (
                  <div className="soluk" key={port}>
                    <strong>{port}</strong>
                    {" · "}{info.service_names?.join(", ") || "servis adı belirsiz"}
                    {" · "}{info.observations} doğrulanmış gözlem
                  </div>
                ))}
              </>
            )}
          </details>
        </>
      ) : (
        <div className="not11 soluk">
          Ağ bilgi belleği henüz oluşturulmadı.
        </div>
      )}
    </div>
  );
}

// ---------- üst beyin (ust_beyn.py) ----------
export function UstBeyn({ d }) {
  if (!d || !d.ust_beyn) return null;
  const u = d.ust_beyn;
  const m = u.model, c = u.canli;
  const adlar = u.komutlar || [];

  // Komut başına model ölçümleri (indeks → komut adı).
  const komutSatir = adlar.map((ad, i) => ({
    ad, i,
    dogrulama: (m.dogrulama || [])[i] ?? 0,
    secim: (m.secim || [])[i] ?? 0,
  }));

  // Bağlamsal doğrulama: "idx|bağlam" → puan
  const baglamsal = Object.entries(m.dogrulama_baglam || {})
    .map(([k, v]) => {
      const [idx, bag] = k.split("|");
      return { ad: adlar[Number(idx)] || idx, bag, puan: v };
    })
    .sort((x, y) => y.puan - x.puan);

  const dogrEsik = m.dogrulama_esigi ?? 0.35;
  const guvenEsik = m.guven_esigi ?? 0.45;

  // "yok" bir EYLEM DEĞİL, pasif varsayılandır: sec() onu hiç seçmez,
  // nötr gözlemlerde sayacı artar. Bu yüzden "seçim" hâkimiyeti
  // hesabına katılmaz; ayrıca pasif oranı olarak gösterilir.
  const pasifIdx = adlar.indexOf("yok");
  const aktifSatir = komutSatir.filter((k) => k.i !== pasifIdx);
  const toplamSecim = aktifSatir.reduce((s, x) => s + x.secim, 0);
  const toplamHepsi = komutSatir.reduce((s, x) => s + x.secim, 0);
  // Tek komut hâkimiyeti: öğrenmenin tek kalıba kilitlenmesi teşhisi.
  const enCok = aktifSatir.reduce(
    (a, b) => (b.secim > (a?.secim ?? -1) ? b : a), null);
  const hakimiyet = toplamSecim && enCok ? enCok.secim / toplamSecim : 0;
  const pasifOran = toplamHepsi
    ? (komutSatir[pasifIdx]?.secim ?? 0) / toplamHepsi : 0;

  // Görüntülenen sayıların hepsi tam sayı olmalı (NaN/undefined kırılmasın).
  const say = (x) => (Number.isFinite(x) ? Math.round(x) : 0)
    .toLocaleString(getLanguage() === "en" ? "en-US" : "tr-TR");
  const ondalik = (x, b = 2) => (Number.isFinite(x) ? x.toFixed(b) : "—");

  const renk = (o) => (o > 0.8 ? "var(--yesil)"
    : o > 0.5 ? "var(--sari)" : "var(--kirmizi)");

  return (
    <div className="kart">
      <h2>{t("Üst beyin")}
        <span className="yan">
          {say(m.samples)} {t("örnek")} · ε {ondalik(m.epsilon, 3)}
        </span>
      </h2>

      <div className="istat">
        <div><div className="sayi">{say(m.tik)}</div>
          <div className="alt">{t("TİK")}</div></div>
        <div><div className="sayi">{say(m.reddedilen)}</div>
          <div className="alt">{t("REDDEDİLEN")}</div></div>
        <div><div className="sayi">{say(c.override_toplam)}</div>
          <div className="alt">{t("OVERRIDE")}</div></div>
        <div><div className="sayi">{say(c.red_toplam)}</div>
          <div className="alt">{t("RED (GÜNLÜK)")}</div></div>
        <div><div className="sayi">%{yuzde(pasifOran)}</div>
          <div className="alt">{t("PASİF ORAN")}</div></div>
      </div>

      <div className="chips" style={{ marginTop: 6 }}>
        <span className="rozet">{t("güven eşiği")} {guvenEsik}</span>
        <span className="rozet">{t("doğrulama eşiği")} {dogrEsik}</span>
        <span className="rozet">{t("override ömrü")} {m.sure_azami} {t("tik")}</span>
        <span className="rozet">{t("marj ölçeği")} {m.marj_olcek}</span>
        <span className="rozet">{t("kanıt çarpanı")} {m.kanit_carpani}</span>
      </div>

      {/* ---- komut komut kanıt tablosu ---- */}
      <table style={{ marginTop: 8 }}>
        <thead><tr><th>{t("komut")}</th><th className="sag">{t("seçim")}</th>
          <th className="sag">{t("doğrulama")}</th><th className="sag">{t("durum")}</th></tr></thead>
        <tbody>
          {komutSatir.map((k) => (
            <tr key={k.ad}>
              <td><b>{k.ad}</b>{k.i === pasifIdx
                ? <span className="not11 soluk"> ({t("pasif")})</span> : null}</td>
              <td className="sag">{say(k.secim)}</td>
              <td className="sag">{ondalik(k.dogrulama)}</td>
              <td className="sag">
                {k.i === pasifIdx ? <span className="rozet">{t("varsayılan")}</span>
                  : k.dogrulama >= dogrEsik
                    ? <span className="rozet ok">{t("onaylı")}</span>
                    : <span className="rozet kotu">{t("kanıtsız")}</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {/* ---- canlı komut dağılımı ---- */}
      <div style={{ marginTop: 8 }}>
        {c.override.length > 0 ? c.override.map((v) => (
          <Cubuk key={v.komut} etiket={v.komut}
            deger={v.n} maks={c.override_toplam}
            renk={renk(v.n / c.override_toplam)}
            sag={`${v.n} · model ${v.model} / keşif ${v.kesif}`} />
        )) : <div className="not11 soluk">{t("aktif günlükte override yok")}</div>}
      </div>

      {hakimiyet > 0.8 && enCok && (
        <div className="not11 hata" style={{ marginTop: 6 }}>
          ⚠ {t("tek komut hâkimiyeti:")} {enCok.ad} {t("seçimlerin")}
          {" "}%{yuzde(hakimiyet)}&apos;ini alıyor — model kilitlenmiş olabilir.
        </div>
      )}

      {/* ---- reddedilme gerekçeleri ---- */}
      {c.red.length > 0 && (
        <>
          <div className="not11 soluk" style={{ marginTop: 8 }}>
            {t("reddedilme gerekçeleri (aktif günlük)")}
          </div>
          <div className="chips">
            {c.red.map((r) => (
              <span key={r.komut + r.gerekce}
                className={"rozet " + (r.gerekce === "guven_yetersiz"
                  ? "uyari" : "kotu")}>
                {r.komut} · {r.gerekce} ×{r.n}
              </span>
            ))}
          </div>
        </>
      )}

      {/* ---- sifirla (konsolidasyon) ---- */}
      <div className="not11 soluk" style={{ marginTop: 8 }}>
        {t("sifirla (konsolidasyon):")} {say(c.sifirla.n)} {t("kez")} · {t("ortalama")}
        {" "}{ondalik(c.sifirla.ort_budanan, 1)} {t("bağlantı budandı")}
        {c.sifirla.links ? ` · ${t("tablo")} ${say(c.sifirla.links)} ${t("bağlantı")}` : ""}
      </div>

      {/* ---- bağlamsal kanıt ---- */}
      {baglamsal.length > 0 && (
        <>
          <div className="not11 soluk" style={{ marginTop: 8 }}>
            {t("bağlamsal doğrulama (kanıt hangi durumda toplandı)")}
          </div>
          <div className="chips">
            {baglamsal.map((b) => (
              <span key={b.ad + b.bag} className="rozet"
                title={t("doğrulama puanı")}>
                {b.ad} @ {b.bag}: {ondalik(b.puan)}
              </span>
            ))}
          </div>
        </>
      )}

      {/* ---- son olaylar ---- */}
      <div className="akis-kisa">
        {c.son_override.slice(0, 8).map((o, i) => (
          <div key={"o" + i} className="satir-olay k-uyku">
            <span className="saat">{saat(o.t)}</span>
            <span className="tur">{o.komut || "?"}</span>
            <span className="metin">
              {t("override")} · {t("güven")} {o.guven} · {o.kaynak}
            </span>
          </div>
        ))}
        {c.son_red.slice(0, 8).map((r, i) => (
          <div key={"r" + i} className="satir-olay k-hata">
            <span className="saat">{saat(r.t)}</span>
            <span className="tur">{r.komut || "?"}</span>
            <span className="metin">
              {t("reddedildi")} · {r.gerekce} · {t("güven")} {r.guven}
            </span>
          </div>
        ))}
        {!c.son_override.length && !c.son_red.length &&
          <div className="not11 soluk">{t("üst beyin olayı yok")}</div>}
      </div>

      <div className="not11 soluk" style={{ marginTop: 6 }}>
        {t("kanıt puanları zeka/ust_beyn.json&apos;dan okunur (organizma kapanışta yazar) · canlı sayılar aktif günlükten gelir (boyuta göre arşivlenir)")}
      </div>
    </div>
  );
}

// ---------- canlı olay akışı ----------
function ozet(k) {
  if (k.obs) return String(k.obs).slice(0, 140);
  const p = [];
  for (const [a, v] of Object.entries(k)) {
    if (a === "t" || a === "kind" || v == null) continue;
    p.push(`${a}=${typeof v === "object" ? JSON.stringify(v) : v}`);
  }
  return p.join(" ").slice(0, 150);
}

export function Akim({ olaylar, bagli }) {
  const [tur, setTur] = useState(null);   // null = hepsi
  const gorunen = olaylar.filter((k) => !tur || k.kind === tur);
  const turler = [...new Set(olaylar.map((k) => k.kind))].slice(0, 14);
  return (
    <div className="kart">
      <h2>{t("Canlı akış")}
        <span className="yan">
          {bagli ? `● ${t("bağlı")}` : `○ ${t("kopuk")}`} · {olaylar.length} {t("olay")}
        </span>
      </h2>
      <div className="chips">
        <button className={"chip" + (tur === null ? " acik" : "")}
          onClick={() => setTur(null)}>{t("hepsi")}</button>
        {turler.map((t) => (
          <button key={t}
            className={"chip" + (tur === t ? " acik" : "")}
            onClick={() => setTur(tur === t ? null : t)}>{t}</button>
        ))}
      </div>
      <div className="akim">
        {gorunen.slice(0, 200).map((k, i) => (
          <div key={i} className={"satir-olay k-" + k.kind}>
            <span className="saat">{saat(k.t)}</span>
            <span className="tur">{k.kind}</span>
            <span className="metin">{ozet(k)}</span>
          </div>
        ))}
        {!gorunen.length && <div className="not11 soluk">{t("olay yok")}</div>}
      </div>
    </div>
  );
}

// ---------- asm öğrenme paneli ----------
export function AsmOgren({ d }) {
  const [durum, setDurum] = useState(null);
  const [cikti, setCikti] = useState("");
  const [yukleniyor, setYukleniyor] = useState(false);
  const [mesaj, setMesaj] = useState(null);
  const [dakika, setDakika] = useState("1");

  useEffect(() => {
    const yenile = async () => {
      try {
        const r = await al("/asm/durum");
        setDurum(r);
      } catch { /* yoksay */ }
    };
    yenile();
    const i = setInterval(yenile, 15000);
    return () => clearInterval(i);
  }, []);

  async function baslat() {
    const dk = Math.min(Math.max(parseFloat(dakika || "1"), 0.1), 600);
    setDakika(String(dk));
    setYukleniyor(true);
    setMesaj(null);
    try {
      const r = await post("/asm/ogren", { dakika: dk });
      setCikti(r.cikti || "");
      if (r.ok) {
        const r2 = await al("/asm/durum");
        setDurum(r2);
        setMesaj(`✓ ${dk} ${t("dakika")} ${t("öğrenme tamamlandı")}`);
      } else {
        setMesaj(`${t("HATA")}: ${r.cikti || r.hata}`);
      }
    } catch (e) {
      setMesaj(`${t("HATA")}: ${e?.message || e}`);
    } finally {
      setYukleniyor(false);
    }
  }

  const say = (x) => (Number.isFinite(x) ? Math.round(x) : 0)
    .toLocaleString(getLanguage() === "en" ? "en-US" : "tr-TR");
  const yuzde2 = (x) => (Number.isFinite(x) ? (x * 100).toFixed(1) : "—");
  const renk = (o) => (o > 0.7 ? "var(--yesil)" : o > 0.4 ? "var(--sari)" : "var(--kirmizi)");

  if (!durum) {
    return (
      <div className="kart">
        <h2>{t("ASM Öğrenme")}<span className="yan">{t("yükleniyor…")}</span></h2>
        <div className="not11 soluk">{t("veri bekleniyor")}</div>
      </div>
    );
  }

  const son20 = durum.son_20 || {};

  return (
    <div className="kart">
      <h2>{t("ASM Öğrenme")}
        <span className="yan">
          {say(durum.toplam_gorev)} {t("görev")} · {t("seviye")} {durum.maks_seviye}
        </span>
      </h2>

      <div className="istat">
        <div><div className="sayi">{say(durum.toplam_gorev)}</div>
          <div className="alt">{t("TOPLAMLI GÖREV")}</div></div>
        <div><div className="sayi">{say(durum.primtik)}</div>
          <div className="alt">{t("PRIMTİK (KALIP)")}</div></div>
        <div><div className="sayi">{say(durum.basarisiz)}</div>
          <div className="alt">{t("BAŞARISIZ ÖNBELLEK")}</div></div>
        <div><div className="sayi">{say(durum.baglam)}</div>
          <div className="alt">{t("BAĞLAM")}</div></div>
      </div>

      <div className="istat" style={{ marginTop: 8 }}>
        <div><div className="sayi">{yuzde2(son20.cozulme_orani)}%</div>
          <div className="alt">{t("SON 20 ÇÖZÜLME ORANI")}</div></div>
        <div><div className="sayi">{say(son20.ort_deneme)}</div>
          <div className="alt">{t("ORT. DENEME")}</div></div>
      </div>

      <div style={{ marginTop: 8 }}>
        <Cubuk etiket={t("Çözüm Oranı")} deger={son20.cozulme_orani || 0}
          maks={1} renk={renk(son20.cozulme_orani || 0)}
          sag={`${yuzde2(son20.cozulme_orani)}%`} />
      </div>

      <div style={{ marginTop: 10, display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
        <input type="number" value={dakika} min="0.1" max="600" step="0.1"
          onChange={(e) => setDakika(e.target.value)}
          style={{ width: 70, padding: 4 }} />
        <span className="not11 soluk">{t("dakika")}</span>
        <button className="dgm" disabled={yukleniyor}
          onClick={baslat}>
          {yukleniyor ? t("Çalışıyor…") : t("Öğren Başlat")}
        </button>
        {mesaj && <span className={"not11 " + (mesaj.startsWith("✓") ? "ok" : "hata")} style={{ marginLeft: 8 }}>{mesaj}</span>}
      </div>

      {cikti && (
        <div className="not11 soluk" style={{ marginTop: 8, whiteSpace: "pre-wrap", fontSize: 12 }}>
          {cikti.slice(0, 2000)}
        </div>
      )}
    </div>
  );
}


// ---------- kod düzenleme durumu paneli ----------

export function KodDurum({ d }) {
  const [kayitlar, setKayitlar] = useState([]);
  const [yukleniyor, setYukleniyor] = useState(true);

  useEffect(() => {
    al("/kod-durum")
      .then((r) => setKayitlar(r.kayitlar || []))
      .catch(() => setKayitlar([]))
      .finally(() => setYukleniyor(false));
  }, []);

  const renk = (kind) =>
    kind === "kod_duzenle_gerialindi" ? "var(--kirmizi)" : "var(--yesil)";

  if (yukleniyor) {
    return (
      <div className="kart">
        <h2>{t("Kod Düzenleme")}<span className="yan">{t("yükleniyor…")}</span></h2>
        <div className="not11 soluk">{t("veri bekleniyor")}</div>
      </div>
    );
  }

  return (
    <div className="kart">
      <h2>{t("Kod Düzenleme (Aşama 4)")}
        <span className="yan">
          {kayitlar.length} kayıt
        </span>
      </h2>
      {kayitlar.length === 0 ? (
        <div className="not11 soluk">{t("henüz kod düzenlemesi yapılmadı")}</div>
      ) : (
        <table className="kod-tablo">
          <thead>
            <tr>
              <th>{t("Zaman")}</th>
              <th>{t("Dosya")}</th>
              <th>{t("Önceki")}</th>
              <th>{t("Yeni")}</th>
              <th>{t("Durum")}</th>
            </tr>
          </thead>
          <tbody>
            {kayitlar.map((k, i) => (
              <tr key={i}>
                <td>{saat(k.t)}</td>
                <td>{k.dosya}</td>
                <td>{k.onceki_bayt ?? "—"}</td>
                <td>{k.yeni_bayt ?? "—"}</td>
                <td>
                  <span
                    className="rozet"
                    style={{ color: renk(k.kind), fontWeight: "bold" }}
                  >
                    {k.kind === "kod_duzenle_gerialindi"
                      ? t("GERİ YÜKLENDİ")
                      : k.mesaj || t("başarılı")}
                  </span>
                  {k.hata && (
                    <span className="not11 soluk" style={{ fontSize: 10 }}>
                      · {k.hata.slice(0, 60)}
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

// ---------- hata sınıflandırması (Faz 1) ----------

export function Hatalar({ d }) {
  const hatalar = d.hatalar || [];
  if (!hatalar.length) {
    return (
      <div className="kart">
        <h2>{t("Hata Sınıflandırması")}</h2>
        <div className="not11 soluk">{t("henüz hata kaydı yok")}</div>
      </div>
    );
  }
  return (
    <div className="kart">
      <h2>{t("Hata Sınıflandırması")}</h2>
      <table>
        <thead>
          <tr>
            <th>{t("tür")}</th><th className="sag">{t("odul")}</th>
            <th className="sag">{t("guven")}</th><th className="sag">{t("eylem")}</th>
          </tr>
        </thead>
        <tbody>
          {hatalar.slice().reverse().map((h, i) => (
            <tr key={i}>
              <td>
                <b>{h.tur}</b> <span className="not11 soluk">{saat(h.t)}</span>
              </td>
              <td className="sag">{h.odul != null ? h.odul.toFixed(2) : "—"}</td>
              <td className="sag">{h.guven != null ? h.guven.toFixed(2) : "—"}</td>
              <td className="sag">{h.eylem}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ---------- karar neden / kanıt (Faz 5) ----------

export function Neden({ d }) {
  const kayitlar = d.neden || [];
  if (!kayitlar.length) {
    return (
      <div className="kart">
        <h2>{t("Neden / Kanıt")}</h2>
        <div className="not11 soluk">{t("henüz karar kaydı yok")}</div>
      </div>
    );
  }
  return (
    <div className="kart">
      <h2>{t("Neden / Kanıt")}</h2>
      <table>
        <thead>
          <tr>
            <th>{t("eylem")}</th><th className="sag">{t("guven")}</th>
            <th className="sag">{t("tehlike")}</th><th>{t("ozellikler")}</th>
          </tr>
        </thead>
        <tbody>
          {kayitlar.slice().reverse().map((k, i) => (
            <tr key={i}>
              <td>
                <b>{k.eylem}</b>
                <span className="not11 soluk">{saat(k.t)}</span>
              </td>
              <td className="sag">{k.guven != null ? k.guven.toFixed(2) : "—"}</td>
              <td className="sag">
                {k.tehlike_olasiligi != null
                  ? (k.tehlike_olasiligi * 100).toFixed(0) + "%"
                  : "—"}
              </td>
              <td className="sag">
                {(k.ozellik_katkilari || []).slice(0, 3).map((ok, j) => (
                  <span key={j}>
                    {ok.ozellik}={ok.agirlik.toFixed(2)}
                    {j < 2 ? " · " : ""}
                  </span>
                ))}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ---------- dışsal geri bildirim (Faz 7) ----------

export function DisSal({ d }) {
  const kayitlar = d.disSal || [];
  if (!kayitlar.length) {
    return (
      <div className="kart">
        <h2>{t("Dışsal Geri Bildirim")}</h2>
        <div className="not11 soluk">{t("henüz geri bildirim yok")}</div>
      </div>
    );
  }
  const iyi = kayitlar.filter((k) => k.deger === "iyi").length;
  const kotu = kayitlar.filter((k) => k.deger === "kotu").length;
  return (
    <div className="kart">
      <h2>{t("Dışsal Geri Bildirim")}</h2>
      <div className="istat">
        <div>
          <div className="sayi">{iyi}</div>
          <div className="alt">{t("İYİ")}</div>
        </div>
        <div>
          <div className="sayi">{kotu}</div>
          <div className="alt">{t("KOTU")}</div>
        </div>
      </div>
      <table>
        <thead>
          <tr><th>{t("değer")}</th><th className="sag">{t("zaman")}</th></tr>
        </thead>
        <tbody>
          {kayitlar.slice().reverse().map((k, i) => (
            <tr key={i}>
              <td><b>{k.deger}</b></td>
              <td className="sag">{saat(k.t)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ---------- komut beyni (komut seçimi ve öğrenme) ----------

export function KomutBeyni({ d }) {
  const [kb, setKb] = useState(null);
  const [yukleniyor, setYukleniyor] = useState(true);

  useEffect(() => {
    let active = true;
    al("/komut-beyn", { headers: tokenBasliklari() })
          .then((result) => {
            if (!active) return;
            setKb(result || {});
            setYukleniyor(false);
          })
          .catch((error) => {
            if (active) {
              setKb(null);
              setYukleniyor(false);
            }
          });
    return () => { active = false; };
  }, []);

  if (yukleniyor) {
    return (
          <div className="kart">
            <h2>{t("Komut Beyni")}</h2>
            <div className="not11 soluk">{t("yükleniyor…")}</div>
          </div>
    );
  }

  if (!kb || (kb.toplam_komut === 0 && Object.keys(kb.komut_skorlari || {}).length === 0)) {
    return (
          <div className="kart">
            <h2>{t("Komut Beyni")}</h2>
            <div className="not11 soluk">{t("komut beyni verisi yok")}</div>
          </div>
    );
  }

  const skorlar = kb.komut_skorlari || {};
  const sirali = Object.entries(skorlar)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 15);

  return (
    <div className="kart">
          <h2>{t("Komut Beyni")}
            <span className="yan">{t("seçim")}: {kb.toplam_secim} · %{yuzde(kb.basari_orani)}</span></h2>
          <div className="istat">
            <div><div className="sayi">{kb.toplam_komut}</div>
              <div className="alt">{t("toplam komut")}</div></div>
            <div><div className="sayi">{kb.basarili_secim}</div>
              <div className="alt">{t("başarılı seçim")}</div></div>
            <div><div className="sayi">{kb.basarisiz_secim}</div>
              <div className="alt">{t("başarısız seçim")}</div></div>
            <div><div className="sayi">%{yuzde(kb.basari_orani)}</div>
              <div className="alt">{t("başarı oranı")}</div></div>
          </div>
          <div className="not11 soluk" style={{ marginTop: 4 }}>
            {t("kategori sayıları:")} {Object.entries(kb.kategori_sayilari || {})
              .map(([k, v]) => `${k}: ${v}`).join(" · ")}
          </div>
          {sirali.length > 0 && (
            <>
              <div className="not11 soluk" style={{ marginTop: 6 }}>
                {t("en yüksek skorlu komutlar")}
              </div>
              <table style={{ marginTop: 4, fontSize: "0.85rem" }}>
                <thead>
                  <tr><th>{t("komut")}</th><th className="sag">{t("skor")}</th></tr>
                </thead>
                <tbody>
                  {sirali.map(([komut, skor]) => (
                    <tr key={komut}>
                      <td>{komut}</td>
                      <td className="sag">{skor.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
          <div className="not11 soluk" style={{ marginTop: 4 }}>
            {t("epsilon")}: {kb.epsilon?.toFixed(3)} ·
            {t("son güncelleme")}: {saat(kb.zaman)}
          </div>
    </div>
  );
}

// ---------- Yaşam / Ölüm (canlı yaşam durumu, ölüm riski, çoğalma) ----------

export function YasamOlum({ d }) {
  const o = d?.yasam_olaylar || {};
  const y = d?.yasam || {};
  const c = d?.canli || {};
  const m = c.mood || {};
  const a = c.act || {};

  return (
    <div className="kart">
      <h2>{t("Yaşam / Ölüm")}</h2>

      <div className="istat" style={{ marginTop: 6 }}>
        <div>
          <div className="sayi">{y.yas ?? "—"}</div>
          <div className="alt">{t("YAŞ")}</div>
        </div>
        <div>
          <div className="sayi">{Math.round((y.bilgelik ?? 0) * 100)}%</div>
          <div className="alt">{t("BİLGELİK")}</div>
        </div>
        <div>
          <div className="sayi">{Math.round((a?.mood_yasam_istegi ?? 0) * 100)}%</div>
          <div className="alt">{t("YAŞAM İSTEĞİ")}</div>
        </div>
        <div>
          <div className="sayi">{y.cocuk_sayisi ?? "—"}</div>
          <div className="alt">{t("ÇOCUK")}</div>
        </div>
      </div>

      {/* Ölüm riski (proaktif) */}
      {o.olum_riski && (
        <div className="not11 soluk" style={{ marginTop: 8 }}>
          <div style={{ fontWeight: 'bold', marginBottom: 4 }}>{t("Ölüm Riski (Proaktif)")}</div>
          <div style={{ fontSize: '0.85rem', marginBottom: 2 }}>
            {t("risk")}: {(o.olum_riski.risk * 100).toFixed(1)}% ·
            {t("yaş")}: {o.olum_riski.yas} ·
            {t("enerji")}: {o.olum_riski.enerji?.toFixed(1)} ·
            {t("açlık")}: {o.olum_riski.aciklik}
          </div>
          <Cubuk etiket={t("ölüm riski")} deger={o.olum_riski.risk * 100} maks={100}
            renk={o.olum_riski.risk > 0.8 ? "var(--kirmizi)" : o.olum_riski.risk > 0.6 ? "var(--sari)" : "var(--yesil)"}
            sag={(o.olum_riski.risk * 100).toFixed(1) + " %"} />
          <span className="not11 soluk">{saat(o.olum_riski.t)}</span>
        </div>
      )}

      {/* Üreme */}
      {o.ureme && (
        <div className="not11 soluk" style={{ marginTop: 8 }}>
          <div style={{ fontWeight: 'bold', marginBottom: 4 }}>{t("Çoğalma")}</div>
          <div style={{ fontSize: '0.85rem', marginBottom: 2 }}>
            {t("cocuk_no")}: {o.ureme.cocuk_no} ·
            {t("yaş")}: {o.ureme.yas} ·
            {t("enerji")}: {o.ureme.enerji?.toFixed(1)} ·
            {t("maliyet")}: {o.ureme.ucret}
          </div>
          <span className="not11 soluk">{saat(o.ureme.t)}</span>
        </div>
      )}

      {/* Yaşam isteği kısıtlaması */}
      {o.yasam_istegi_kritik && (
        <div className="not11 hata" style={{ marginTop: 8 }}>
          <div style={{ fontWeight: 'bold', marginBottom: 4 }}>{t("Yaşam İsteği Kritik — Keşif Kısıtlandı")}</div>
          <div style={{ fontSize: '0.85rem', marginBottom: 2 }}>
            {t("engelli")}: {o.yasam_istegi_kritik.engelli} ·
            {t("kalan")}: {o.yasam_istegi_kritik.kalan}
          </div>
          <span className="not11 soluk">{saat(o.yasam_istegi_kritik.t)}</span>
        </div>
      )}

      {/* Son düşünce (ölüm anında) */}
      {o.son_dusunce && (
        <div className="not11 soluk" style={{ marginTop: 8, borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: 8 }}>
          <div style={{ fontWeight: 'bold', marginBottom: 4 }}>{t("Son Düşunce")}</div>
          <div style={{ fontSize: '0.85rem', marginBottom: 2 }}>{o.son_dusunce.icerik}</div>
          <span className="not11 soluk">{t("sebep")}: {o.son_dusunce.sebep} · {saat(o.son_dusunce.t)}</span>
        </div>
      )}

      {/* Ölüm */}
      {o.olum && (
        <div className="not11 hata" style={{ marginTop: 8 }}>
          <div style={{ fontWeight: 'bold', marginBottom: 4 }}>{t("ÖLÜM")}</div>
          <div style={{ fontSize: '0.85rem', marginBottom: 2 }}>
            {t("sebep")}: {o.olum.sebep} ·
            {t("yaş")}: {o.olum.yas} ·
            {t("cocuk")}: {o.olum.cocuk}
          </div>
          <span className="not11 soluk">{saat(o.olum.t)}</span>
        </div>
      )}

      {/* Canlanma */}
      {o.canlanma && (
        <div className="not11 ok" style={{ marginTop: 8 }}>
          <div style={{ fontWeight: 'bold', marginBottom: 4 }}>{t("Canlanma")}</div>
          <div style={{ fontSize: '0.85rem', marginBottom: 2 }}>
            {t("sayi")}: {o.canlanma.sayi} ·
            {t("sebep")}: {o.canlanma.sebep} ·
            {t("yaşam_istegi")}: {(o.canlanma.yasam_istegi ?? 0).toFixed(2)}
          </div>
          <span className="not11 soluk">{saat(o.canlanma.t)}</span>
        </div>
      )}

      {!o.olum_riski && !o.ureme && !o.yasam_istegi_kritik && !o.son_dusunce && !o.olum && !o.canlanma && (
        <div className="not11 soluk">{t("henüz yaşam / ölüm olayı yok")}</div>
      )}
    </div>
  );
}
