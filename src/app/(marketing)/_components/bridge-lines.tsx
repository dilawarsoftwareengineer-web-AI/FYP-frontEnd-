/** The bridge motif: two curves that meet. Decorative only. */
export function BridgeLines() {
  return (
    <svg aria-hidden className="pointer-events-none absolute inset-x-0 bottom-0 h-2/3 w-full text-highlight/25" viewBox="0 0 1200 400" preserveAspectRatio="none" fill="none">
      <path d="M-20 360 C 260 120, 520 120, 760 300" stroke="currentColor" strokeWidth="1.5" />
      <path d="M440 300 C 680 90, 940 90, 1220 330" stroke="currentColor" strokeWidth="1.5" />
    </svg>
  );
}
