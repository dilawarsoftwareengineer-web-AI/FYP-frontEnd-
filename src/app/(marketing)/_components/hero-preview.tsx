/** A static, clearly labelled example of what an investor sees. No platform data. */
const REVENUE = [
  { year: "FY22", value: 6.1 },
  { year: "FY23", value: 8.4 },
  { year: "FY24", value: 11.2 },
];

export function HeroPreview() {
  return (
    <figure className="w-full max-w-md justify-self-center rounded-xl border border-border bg-surface p-5 text-ink shadow-lg lg:justify-self-end">
      <figcaption className="mb-4 text-xs font-medium text-muted">Illustrative example, not a real business</figcaption>
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="font-display text-md font-semibold">Example Agri Supplies</p>
          <p className="text-sm text-muted">Agritech · Multan</p>
        </div>
        <span className="rounded-full border border-success-border bg-success-bg px-2.5 py-1 text-xs font-medium text-success">Verified documents</span>
      </div>
      <dl className="mt-4 grid grid-cols-2 gap-3">
        <div className="rounded-lg bg-subtle p-3">
          <dt className="text-xs text-muted">Funding sought</dt>
          <dd className="tabular text-lg font-semibold">PKR 15M</dd>
        </div>
        <div className="rounded-lg bg-subtle p-3">
          <dt className="text-xs text-muted">Trust Score</dt>
          <dd className="tabular text-lg font-semibold">86 <span className="text-sm font-normal text-muted">/ 100</span></dd>
        </div>
      </dl>
      <p className="mt-4 text-xs text-muted">Revenue (PKR, millions)</p>
      <ul className="mt-2 grid h-28 grid-cols-3 items-end gap-4">
        {REVENUE.map((r) => (
          <li key={r.year} className="flex h-full flex-col justify-end text-center text-xs">
            <span className="tabular text-ink">{r.value}</span>
            <span aria-hidden className="mt-1 block rounded-t bg-primary" style={{ height: `${(r.value / 12) * 65}%` }} />
            <span className="mt-1 text-muted">{r.year}</span>
          </li>
        ))}
      </ul>
      <div className="mt-4 border-t border-border pt-3">
        <p className="text-sm font-semibold">Why this match?</p>
        <p className="text-sm text-muted">Sector and stage fit the investor&apos;s preferences, and the ask is within their ticket range.</p>
      </div>
    </figure>
  );
}
