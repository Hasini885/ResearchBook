/** Keep the editor and its draft intact unless deletion succeeds. */
export async function deleteNoteAndClose(
  deleteNote: () => Promise<void>,
  onDeleted: () => void,
  onError: (error: unknown) => void,
): Promise<void> {
  try {
    await deleteNote();
  } catch (error) {
    onError(error);
    return;
  }
  onDeleted();
}
