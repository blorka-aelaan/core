import assert from "node:assert/strict";
import { EventEmitter } from "node:events";
import net from "node:net";
import test from "node:test";
import { kapiDogrula, kapiGonder } from "./api.js";

test("kapı komutları door.py JSON zarfına çevrilir", () => {
  assert.deepEqual(kapiDogrula("shock:12.5"), {
    type: "shock",
    payload: 12.5,
  });
  assert.deepEqual(kapiDogrula("gorev:/tmp/gorev"), {
    type: "gorev",
    payload: "/tmp/gorev",
  });
  assert.deepEqual(kapiDogrula("ac"), { type: "ac" });
  assert.deepEqual(kapiDogrula("selam"), {
    type: "raw",
    payload: "selam",
  });
});

test("geçersiz ve satır eklemeli kapı girdileri reddedilir", () => {
  assert.equal(kapiDogrula("shock:201"), null);
  assert.equal(kapiDogrula("shock:12x"), null);
  assert.equal(kapiDogrula("gorev:"), null);
  assert.equal(kapiDogrula("selam\nshock:200"), null);
});

test("kapı isteği JSON olarak gönderilir ve yanıtı çözümlenir", async (t) => {
  const yazilanlar = [];
  t.mock.method(net, "connect", (_adres, baglandi) => {
    const soket = new EventEmitter();
    soket.write = (veri) => {
      yazilanlar.push(veri);
      queueMicrotask(() => soket.emit(
        "data", Buffer.from('{"type":"ok","ack":"gorev"}\n'),
      ));
    };
    soket.destroy = () => {};
    queueMicrotask(baglandi);
    return soket;
  });

  const cevap = await kapiGonder(kapiDogrula("gorev:/tmp/gorev"));
  assert.deepEqual(JSON.parse(yazilanlar[0]), {
    type: "gorev",
    payload: "/tmp/gorev",
  });
  assert.deepEqual(cevap, {
    ok: true,
    durum: { type: "ok", ack: "gorev" },
  });
});

test("kapı protokolündeki hata başarılı yanıt sayılmaz", async (t) => {
  t.mock.method(net, "connect", (_adres, baglandi) => {
    const soket = new EventEmitter();
    soket.write = () => queueMicrotask(() => soket.emit(
      "data", Buffer.from('{"type":"error","error":"invalid_suggestion"}\n'),
    ));
    soket.destroy = () => {};
    queueMicrotask(baglandi);
    return soket;
  });

  const cevap = await kapiGonder({ type: "gorev", payload: "" });
  assert.equal(cevap.ok, false);
  assert.equal(cevap.hata, "invalid_suggestion");
});

test("bozuk kapı yanıtı başarı gibi raporlanmaz", async (t) => {
  t.mock.method(net, "connect", (_adres, baglandi) => {
    const soket = new EventEmitter();
    soket.write = () => queueMicrotask(() => soket.emit(
      "data", Buffer.from("not-json\n"),
    ));
    soket.destroy = () => {};
    queueMicrotask(baglandi);
    return soket;
  });

  const cevap = await kapiGonder({ type: "status" });
  assert.equal(cevap.ok, false);
  assert.equal(cevap.hata, "kapı geçersiz JSON yanıtı verdi");
});
