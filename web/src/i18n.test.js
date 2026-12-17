import test from "node:test";
import assert from "node:assert/strict";
import { getLanguage, setLanguage, t } from "./i18n.js";

test("dashboard labels switch between Turkish and English", () => {
  setLanguage("tr");
  assert.equal(getLanguage(), "tr");
  assert.equal(t("Vital"), "Vital");

  setLanguage("en");
  assert.equal(getLanguage(), "en");
  assert.equal(t("Vital"), "Vitals");
  assert.equal(t("unmapped dynamic data"), "unmapped dynamic data");

  setLanguage("tr");
  assert.equal(t("Vital"), "Vital");
});

test("unsupported dashboard languages are rejected", () => {
  assert.throws(() => setLanguage("de"), /Unsupported dashboard language/);
});

test("language changes update the document and persist the preference", () => {
  const previousWindow = globalThis.window;
  const previousDocument = globalThis.document;
  const stored = new Map();
  globalThis.window = {
    localStorage: {
      getItem: (key) => stored.get(key) ?? null,
      setItem: (key, value) => stored.set(key, value),
    },
  };
  globalThis.document = { documentElement: { lang: "tr" } };

  try {
    setLanguage("en");
    assert.equal(document.documentElement.lang, "en");
    assert.equal(stored.get("core-language"), "en");
  } finally {
    if (previousWindow === undefined) delete globalThis.window;
    else globalThis.window = previousWindow;
    if (previousDocument === undefined) delete globalThis.document;
    else globalThis.document = previousDocument;
    setLanguage("tr");
  }
});
