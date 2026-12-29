/** Unsaved form edits, kept for this browser tab only so a refresh does not lose them.
 *  Never pass identity numbers or other sensitive values in here. Cleared on sign-out. */
const PREFIX = "vb.draft.";

export function readDraft<T extends object>(key: string): Partial<T> {
  if (typeof window === "undefined") return {};
  try {
    return JSON.parse(window.sessionStorage.getItem(PREFIX + key) ?? "{}") as Partial<T>;
  } catch {
    return {};
  }
}

/** Stores only the listed fields that differ from the saved record; removes the draft when none do. */
export function writeDraft<T extends object>(key: string, current: T, saved: T, fields: (keyof T)[]) {
  const changed = fields.filter((f) => JSON.stringify(current[f]) !== JSON.stringify(saved[f]));
  try {
    if (!changed.length) window.sessionStorage.removeItem(PREFIX + key);
    else window.sessionStorage.setItem(PREFIX + key, JSON.stringify(Object.fromEntries(changed.map((f) => [f, current[f]]))));
  } catch {
    // Storage full or blocked: the form still works, only refresh recovery is lost.
  }
}

export function clearDrafts() {
  if (typeof window === "undefined") return;
  Object.keys(window.sessionStorage)
    .filter((k) => k.startsWith(PREFIX))
    .forEach((k) => window.sessionStorage.removeItem(k));
}
