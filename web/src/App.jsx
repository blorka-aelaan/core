import { useEffect, useState } from "react";
import { getLanguage, setLanguage as saveLanguage, t } from "./i18n.js";
import {
  al, post, Vital, Evren, Atolye, Kullan, Ag, Beyin, Uyku, Uzuv, Ders, Kapi, Akim, UstBeyn, AsmOgren, KodDurum, sure,
  YerelSurec, SurecPolitikasi, Hatalar, Neden, DisSal, Organizma, KomutBeyni, YasamOlum,
} from "./panels.jsx";

// ---------- canlı pano bağlamı: SSE + ilk yükleme ----------
function usePano() {
  const [durum, setDurum] = useState(null);
  const [olaylar, setOlaylar] = useState([]);
  const [bagli, setBagli] = useState(false);
  useEffect(() => {
    let es = null;
    al("/state").then(setDurum).catch(() => {});
    al("/feed?n=250").then(setOlaylar).catch(() => {});
    try {
      es = new EventSource("/api/stream");
      es.onopen = () => setBagli(true);
      es.onerror = () => setBagli(false);
      es.addEventListener("state", (e) => {
        try { setDurum(JSON.parse(e.data)); } catch { /* yoksay */ }
      });
      es.addEventListener("feed", (e) => {
        try { setOlaylar(JSON.parse(e.data)); } catch { /* yoksay */ }
      });
      es.addEventListener("journal", (e) => {
        try {
          const y = JSON.parse(e.data);
          // gelen olaylar eski→yeni; akış yeni en üstte
          setOlaylar((a) => [...y.slice().reverse(), ...a].slice(0, 400));
        } catch { /* yoksay */ }
      });
    } catch {
      setBagli(false);
    }
    return () => { if (es) es.close(); };
  }, []);
  return { durum, olaylar, bagli };
}

function ServisRozet({ ad, v }) {
  return (
    <span className={"rozet " + (v?.aktif ? "ok" : "kotu")}
      style={{ marginRight: 6 }}>
      {ad}: {v?.durum || "?"}{v?.pid ? ` · ${v.pid}` : ""}
    </span>
  );
}

export default function App() {
  const { durum, olaylar, bagli } = usePano();
  const [not, setNot] = useState(null);
  const [language, setLanguage] = useState(getLanguage);

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  function chooseLanguage(next) {
    saveLanguage(next);
    setLanguage(next);
  }

  async function yonet(action, etiket) {
    if (!window.confirm(`${t(etiket)}?\n(${t("Temiz sinyal → systemd geri getirir.")})`)) {
      return;
    }
    try {
      const r = await post("/manage", { action });
      setNot(r.ok ? `✓ ${t(etiket)} — ${r.not}` : `${t("HATA")}: ${r.cikti || r.hata}`);
    } catch (e) {
      setNot(`${t("HATA")}: ${e?.message || e}`);
    }
    setTimeout(() => setNot(null), 8000);
  }

  const c = durum?.canli, s = durum?.servisler, sistem = durum?.sistem;
  const uyariMetni = Array.isArray(sistem?.uyari)
    ? sistem.uyari.join(' · ')
    : (typeof sistem?.uyari === 'string' && sistem.uyari.trim().length > 0
      ? sistem.uyari
      : t("bilinmeyen durum"));
  return (
    <>
      {sistem && (
        <div className={"not11 " + (sistem.durum === "degraded" ? "hata" : sistem.durum === "bekleniyor" ? "soluk" : "ok")} style={{ marginBottom: 8 }}>
          {sistem.durum === "güvenilir" && t("sistem durumu: güvenilir")}
          {sistem.durum === "bekleniyor" && t("sistem durumu: bekleniyor / veri henüz oluşmadı")}
          {sistem.durum === "degraded" && (`${t("sistem durumu: degraded")} — ${uyariMetni}`)}
        </div>
      )}
      <div className="baslik">
        <h1>CORE</h1>
        <span>
          <span className={"nokta " + (c?.uyariyor ? "canli" : "uyari")} />
          {c ? (c.uyariyor ? `${c.ad} — ${t("yaşıyor")}` : `${c.ad} — ${t("sessiz")}`)
            : t("bağlanıyor…")}
        </span>
        <span className="kesit">
          {durum ? `${t("çalışma")} ${sure(c?.uptime_s)}` : ""}
          {c?.son_act_s != null ? ` · ${t("son nabız")} ${c.son_act_s} ${t("sn")}` : ""}
          {durum ? ` · ${durum.toplam_satir} ${t("jurnal satırı")}` : ""}
          {durum?.bozuk ? ` · ${durum.bozuk} ${t("bozuk")}` : ""}
        </span>
        <span className="sag">
          <div className="dil-secici" role="group" aria-label={t("Dil")}>
            <button type="button" className={"dgm tiny" + (language === "tr" ? " secili" : "")}
              aria-pressed={language === "tr"} onClick={() => chooseLanguage("tr")}>TR</button>
            <button type="button" className={"dgm tiny" + (language === "en" ? " secili" : "")}
              aria-pressed={language === "en"} onClick={() => chooseLanguage("en")}>EN</button>
          </div>
          {s && <>
            <ServisRozet ad={t("organizma")} v={s.organizma} />
            <ServisRozet ad={t("ag")} v={s.ag} />
            <button className="dgm tiny"
              onClick={() => yonet("restart_main", "organizmayı yeniden başlat")}>
              ↻ {t("organizma")}</button>
            <button className="dgm tiny"
              onClick={() => yonet("restart_ag", "ag'yi yeniden başlat")}>
              ↻ {t("ag")}</button>
          </>}
          <span className={"rozet " + (bagli ? "ok" : "kotu")}>
            SSE {bagli ? `● ${t("bağlı")}` : `○ ${t("kopuk")}`}
          </span>
        </span>
      </div>
      {not && (
        <div className={"not11 " + (/^(HATA|ERROR)/.test(not) ? "hata" : "ok")}
          style={{ marginBottom: 8 }}>{not}</div>
      )}
      <div className="izgara">
        <div className="sutun">
          <Vital d={durum} />
          {durum && <Organizma d={durum} />}
          {durum && <YasamOlum d={durum} />}
          {durum && <Evren d={durum} />}
          {durum && <YerelSurec d={durum} />}
          <SurecPolitikasi />
          {durum && <Atolye d={durum} />}
          {durum && <Kullan d={durum} />}
          {durum && <KomutBeyni d={durum} />}
        </div>
        <div className="sutun">
          {durum && <UstBeyn d={durum} />}
          {durum && <AsmOgren d={durum} />}
          {durum && <Beyin d={durum} />}
          {durum && <Uzuv d={durum} />}
          {durum && <Ders d={durum} />}
          {durum && <Hatalar d={durum} />}
          {durum && <Neden d={durum} />}
          {durum && <DisSal d={durum} />}
        </div>
        <div className="sutun">
          <Akim olaylar={olaylar} bagli={bagli} />
          <Kapi />
          {durum && <Uyku d={durum} />}
          {durum && <KodDurum d={durum} />}
          {durum && <Ag d={durum} />}
        </div>
      </div>
    </>
  );
}
