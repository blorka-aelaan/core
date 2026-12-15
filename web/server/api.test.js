import assert from "node:assert/strict";
import test from "node:test";
import { processPolicyValidate } from "./api.js";

test("process policy keeps only valid exact names", () => {
  assert.deepEqual(
    processPolicyValidate({
      enabled: true,
      allow_stop: ["firefox", "firefox", "editor"],
    }),
    {
      politika: {
        enabled: true,
        allow_stop: ["firefox", "editor"],
      },
    },
  );
});

test("process policy rejects shell launch and protected names", () => {
  assert.match(
    processPolicyValidate({
      enabled: true,
      allow_stop: [],
      start_allowlist: ["shell"],
    }).hata,
    /başlatma allowlist'i desteklenmiyor/,
  );
  assert.match(
    processPolicyValidate({ enabled: true, allow_stop: ["bash"] }).hata,
    /sistem süreçleri yasak/,
  );
});

test("process policy rejects malformed names and oversized lists", () => {
  assert.ok(processPolicyValidate({
    enabled: true,
    allow_stop: ["not a process"],
  }).hata);
  assert.ok(processPolicyValidate({
    enabled: true,
    allow_stop: Array(21).fill("editor"),
  }).hata);
});
