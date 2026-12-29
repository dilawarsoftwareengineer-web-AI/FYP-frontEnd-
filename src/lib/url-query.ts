/**
 * Changes the query of the current address. `history.replaceState` updates `window.location` at once and Next
 * keeps `useSearchParams` in step, so two changes made quickly build on each other. `router.replace` from a
 * `useSearchParams` snapshot lost the first one.
 */
export function replaceQuery(change: (next: URLSearchParams) => void) {
  const next = new URLSearchParams(window.location.search);
  change(next);
  const qs = next.toString();
  window.history.replaceState(null, "", qs ? `?${qs}` : window.location.pathname);
}
