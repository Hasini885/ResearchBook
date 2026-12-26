import assert from "node:assert/strict";
import test from "node:test";
import { deleteNoteAndClose } from "../src/components/studio/deleteNote.ts";

test("failed note deletion reports the error and preserves the draft and editor", async () => {
  const error = new Error("Delete failed");
  const draft = { title: "Research", content: "Unsaved text" };
  let open = true;
  let storedDraft = draft;
  const errors = [];
  await deleteNoteAndClose(
    async () => { throw error; },
    () => { open = false; storedDraft = null; },
    (e) => errors.push(e),
  );
  assert.equal(open, true);
  assert.equal(storedDraft, draft);
  assert.deepEqual(errors, [error]);
});

test("successful note deletion clears the draft and closes the editor", async () => {
  const draft = { content: "Unsaved text" };
  let open = true;
  let storedDraft = draft;
  let deleted = false;
  await deleteNoteAndClose(
    async () => { deleted = true; },
    () => { assert.equal(deleted, true); open = false; storedDraft = null; },
    () => assert.fail("Unexpected deletion error"),
  );
  assert.equal(open, false);
  assert.equal(storedDraft, null);
});
