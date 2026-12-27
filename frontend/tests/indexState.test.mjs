// node --experimental-strip-types --test tests/indexState.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { indexState } from "../src/components/sources/indexState.ts";

test("đang đọc bằng bộ khác không phải là tạm dừng", () => {
  assert.equal(indexState({ phase: "indexing", notice: null }), "reading");
  assert.equal(indexState({ phase: "indexing", notice: "fallback" }), "fallback");
  assert.equal(indexState({ phase: "indexing", notice: "retry" }), "waiting");
});

test("ngoài lúc đang đọc thì giữ nguyên giai đoạn, kể cả khi có thông báo đổi bộ", () => {
  for (const phase of ["off", "downloading", "ready", "error"]) {
    assert.equal(indexState({ phase, notice: "fallback" }), phase);
  }
});
