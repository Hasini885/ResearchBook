// node --experimental-strip-types --test tests/providerPlacement.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { placeProviders, placementOf } from "../src/lib/providerPlacement.ts";

const provider = (id, key = false) => ({
  id,
  has_key: key,
  available: key,
  enabled: true,
  selected_model: `${id}-model`,
});
const ids = ({ active, idle }) => [active.map((p) => p.id), idle.map((p) => p.id)];

test("hãng có key và đã chọn model nằm ở nhóm đang dùng, hãng có key khác xếp trước hãng chưa có", () => {
  const off = { ...provider("c", true), enabled: false };
  assert.deepEqual(ids(placeProviders([provider("a"), provider("b", true), off])), [["b"], ["c", "a"]]);
});

test("thẻ đang mở giữ chỗ sau khi lưu key, đóng lại mới chuyển nhóm", () => {
  const before = [provider("a"), provider("b"), provider("c")];
  const held = { b: placementOf(before[1]) };
  const after = [before[0], provider("b", true), before[2]];
  assert.deepEqual(ids(placeProviders(after, held)), [[], ["a", "b", "c"]]);
  assert.deepEqual(ids(placeProviders(after)), [["b"], ["a", "c"]]);
});

test("thẻ đang mở giữ chỗ sau khi xoá key", () => {
  const held = { b: placementOf(provider("b", true)) };
  const after = [provider("a", true), provider("b"), provider("c")];
  assert.deepEqual(ids(placeProviders(after, held)), [["a", "b"], ["c"]]);
});
