# VentureBridge Design Specification

Status: v1 (2026-12). Applies to `src/app/**`, `src/components/**`. Implements MasterPrompt Phase 3-5.
Principles and patterns only; no proprietary assets, logos, or code copied from any referenced product.

---

> **2026-12-27:** on branch `feature/ui-redesign` the signed-in screens use the Astryx neutral theme with one brand colour, one typeface and one radius. Where that differs from this spec (navy sidebar, second display typeface, pill buttons), see [docs/ui-redesign/REPORT.md](../ui-redesign/REPORT.md). Public marketing pages still follow this spec.

## 0. Brand redesign (current; overrides sections 2, 3 and 4.1-4.2 where they differ)

Source of truth for values: `src/app/globals.css`.

- **Palette:** midnight navy `#101323`, royal violet `#5824A8` (primary), rich purple `#7026C8`, soft lavender `#B58AEF`, champagne `#F4D8B9`, warm off-white `#F8F6F3`. Muted text is `#5F6177`, darker than the brief's slate `#73758A`, which is too faint for small text.
- **Gradient:** champagne, lavender, violet, navy. Utilities `vb-hero`, `vb-aurora` (auth), `vb-wash` (inner page titles), `vb-deep` (closing band), `vb-sidebar`. Text on gradients is navy on the light end and white from violet downwards.
- **Type:** Plus Jakarta Sans for `h1`, `h2` and figures; Inter for body and UI.
- **Shape:** pill buttons; radii 6 / 10 / 16 / 22px; soft violet-tinted shadows on cards.
- **Motion:** entrance rise and floating orbit items only; all disabled by `prefers-reduced-motion`.
- **Home:** transparent nav over the hero; two-tone headline left, orbital illustration right (illustrated anonymous portraits, no photos, no invented statistics); capability strip in place of partner logos.
- **Auth:** brand panel beside a floating form card. "Remember me on this device" stores the email address only; session length is set by the server.

## 1. What makes the reference products look professional

| Pattern | Where it is visible | Rule for VentureBridge |
|---|---|---|
| Neutral canvas, one accent | Stripe Dashboard, Mercury, Linear | Off-white page, white panels; blue only for primary action, links, focus, selected state. |
| Hairline borders over shadows | Stripe, Vercel, Linear, Primer | 1px `#E2E8F0` borders define structure; shadows only on floating layers (menus, dialogs, toasts). |
| Dense, quiet tables | Stripe payments list, Carta cap table, PitchBook, Crunchbase | 40px rows, 13-14px text, right-aligned tabular numbers, no zebra, row hover only. |
| Numbers are the hero, not decoration | Mercury balances, Ramp/Brex spend | KPI = label + value + period delta + context; no animated counters, no icons in coloured circles. |
| Small type scale; weight, not size, for hierarchy | Linear, Vercel | Page title 20-24px; sections 16px semibold; body 14px. |
| Dark, calm navigation | Mercury, banking portals | Navy sidebar, grouped sections, single active indicator. |
| Honest empty/loading states | Primer, Polaris, Atlassian | Skeletons match content shape; empty states state the next action in one sentence. |
| Restrained status colour | Carbon tags, Atlassian lozenges, Polaris badges | Small tinted badges with text; colour never the only signal. |
| Charts with minimal ink | Stripe, Primer data-vis | Horizontal gridlines only, 2px lines, units in axis/tooltip, table alternative. |

Sources (principles only):
- Stripe Apps design and UI patterns: https://docs.stripe.com/stripe-apps/design , https://docs.stripe.com/stripe-apps/patterns
- GitHub Primer data visualization: https://primer.style/product/ui-patterns/data-visualization/ (2px lines; text 4.5:1, marks 3:1; max 5 lines; vary dash/marker not only colour; table/CSV alternative)
- IBM Carbon data table: https://carbondesignsystem.com/components/data-table/usage/ (row sizes 24/32/40/48/64, 40 default; toolbar and pagination match row height; batch action bar replaces toolbar on selection; max 5 toolbar actions)
- Shopify Polaris: https://polaris.shopify.com/design , https://polaris.shopify.com/components/tables/index-table
- Atlassian Design System: https://atlassian.design/foundations/spacing , https://atlassian.design/components/lozenge
- Linear UI redesign notes: https://linear.app/now/how-we-redesigned-the-linear-ui
- Vercel Geist: https://vercel.com/geist/introduction
- Pattern galleries: https://mobbin.com , https://refero.design , https://dribbble.com/tags/fintech_dashboard
- WCAG 2.2 contrast minimum: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum

---

## 2. Design tokens

### 2.1 Contrast-verified changes vs current `globals.css`
Measured WCAG ratios (on white / on page `#F5F7FA`):
- `#64748B` muted text = 4.76 / **4.43, fails on page bg**. Replace with `#5B6B80` (5.44 / 5.07).
- `#B7791F` warning = **3.64, fails as text**. Keep as fill/icon only; warning text `#946200` (5.24 / 4.88).
- Primary `#2563EB` 5.17 / 4.82, success `#16805D` 4.91 / 4.57, danger `#C24141` 5.09 / 4.74, ink `#17212F` 16.2: pass.
- On navy `#142D43`: white 14.13, `#CBD5E1` 9.52, `#94A3B8` 5.51 (section labels).
- `#94A3B8` on white = 2.56: disabled/decorative only, never meaningful text.

### 2.2 Paste into `src/app/globals.css` (replaces the `:root` and `@theme inline` blocks)

```css
@import "tailwindcss";

@theme {
  /* Brand */
  --color-primary: #2563eb;
  --color-primary-hover: #1d4ed8;
  --color-primary-active: #1e40af;
  --color-primary-subtle: #eff4ff;   /* selected rows, active list item */
  --color-primary-border: #bfd3fe;

  /* Navigation (dark navy sidebar) */
  --color-navy: #142d43;
  --color-navy-hover: #1c3a55;
  --color-navy-active: #234766;
  --color-navy-border: #23405b;
  --color-navy-text: #cbd5e1;        /* 9.5:1 */
  --color-navy-label: #94a3b8;       /* 5.5:1, section headings */

  /* Neutrals */
  --color-page: #f5f7fa;
  --color-surface: #ffffff;
  --color-subtle: #f8fafc;           /* table header, input addon, panel footer */
  --color-hover: #f1f5f9;            /* row hover, ghost hover */
  --color-ink: #17212f;              /* 16.2:1 */
  --color-ink-2: #334155;            /* labels, secondary headings */
  --color-muted: #5b6b80;            /* 5.07:1 on page */
  --color-faint: #94a3b8;            /* disabled, placeholder icons only */
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;    /* inputs, secondary buttons */
  --color-skeleton: #edf1f5;

  /* Semantic: text / bg / border */
  --color-success: #147653;
  --color-success-bg: #ecf7f2;
  --color-success-border: #b7e0cd;
  --color-warning: #946200;          /* text */
  --color-warning-fill: #b7791f;     /* icons, bars only */
  --color-warning-bg: #fdf6e7;
  --color-warning-border: #f0d9a8;
  --color-danger: #c24141;
  --color-danger-hover: #a83636;
  --color-danger-bg: #fcefef;
  --color-danger-border: #f1c4c4;
  --color-info: #0e7490;             /* 5.36:1 */
  --color-info-bg: #ecf8fb;

  /* Chart palette, in order; every colour >= 4.5:1 on white so it may also label text */
  --color-chart-1: #2563eb; /* blue  5.17 */
  --color-chart-2: #0f766e; /* teal  5.47 */
  --color-chart-3: #b45309; /* amber 5.02 */
  --color-chart-4: #be185d; /* rose  6.04 */
  --color-chart-5: #475569; /* slate 7.58 */
  --color-chart-grid: #eef2f6;
  --color-chart-axis: #cbd5e1;

  /* Typography */
  --font-sans: var(--font-inter), ui-sans-serif, system-ui, sans-serif;
  --font-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
  --text-xs: 0.75rem;    --text-xs--line-height: 1rem;        /* 12/16 meta, badges */
  --text-sm: 0.8125rem;  --text-sm--line-height: 1.25rem;     /* 13/20 tables, labels */
  --text-base: 0.875rem; --text-base--line-height: 1.375rem;  /* 14/22 app body */
  --text-md: 1rem;       --text-md--line-height: 1.5rem;      /* 16/24 section titles, marketing body */
  --text-lg: 1.25rem;    --text-lg--line-height: 1.75rem;     /* 20/28 page title */
  --text-xl: 1.5rem;     --text-xl--line-height: 2rem;        /* 24/32 KPI values */
  --text-2xl: 2rem;      --text-2xl--line-height: 2.5rem;     /* 32/40 marketing H2 */
  --text-3xl: 2.75rem;   --text-3xl--line-height: 3.25rem;    /* 44/52 marketing H1, desktop only */
  --font-weight-normal: 400;
  --font-weight-medium: 500;
  --font-weight-semibold: 600;
  --tracking-tight: -0.011em;

  /* Spacing: 4px grid. Tailwind 4 multiplies this: p-1=4, p-2=8, p-3=12, p-4=16, p-5=20, p-6=24, p-8=32 */
  --spacing: 0.25rem;

  /* Radii */
  --radius-sm: 4px;   /* badges, checkboxes, chips */
  --radius-md: 6px;   /* buttons, inputs */
  --radius-lg: 8px;   /* cards, panels, menus, toasts */
  --radius-xl: 12px;  /* dialogs only */

  /* Shadows: floating layers only */
  --shadow-xs: 0 1px 2px rgb(16 24 40 / 0.05);
  --shadow-sm: 0 1px 3px rgb(16 24 40 / 0.08), 0 1px 2px rgb(16 24 40 / 0.04);
  --shadow-md: 0 4px 12px rgb(16 24 40 / 0.08), 0 1px 3px rgb(16 24 40 / 0.06);
  --shadow-lg: 0 12px 32px rgb(16 24 40 / 0.14), 0 2px 6px rgb(16 24 40 / 0.06);

  /* Motion */
  --ease-standard: cubic-bezier(0.2, 0, 0, 1);
  --ease-exit: cubic-bezier(0.4, 0, 1, 1);
  --duration-fast: 120ms;   /* hover, colour */
  --duration-base: 180ms;   /* menus, tabs, sidebar collapse */
  --duration-slow: 240ms;   /* dialogs, drawers */

  /* Layout */
  --container-content: 1280px;
  --container-prose: 720px;
  --sidebar-w: 248px;
  --sidebar-w-collapsed: 64px;
  --topbar-h: 56px;
}

@layer base {
  html { -webkit-text-size-adjust: 100%; }
  body {
    background: var(--color-page);
    color: var(--color-ink);
    font-family: var(--font-sans);
    font-size: var(--text-base);
    line-height: var(--text-base--line-height);
    font-feature-settings: "cv11", "ss01";
    -webkit-font-smoothing: antialiased;
  }
  *, ::before, ::after { border-color: var(--color-border); }
  h1, h2, h3 { letter-spacing: var(--tracking-tight); color: var(--color-ink); }
  :focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }
  ::selection { background: #dbe7ff; }
}

@utility tabular { font-variant-numeric: tabular-nums; }
@utility num { font-variant-numeric: tabular-nums; text-align: right; white-space: nowrap; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

Migration note: existing class names (`bg-primary`, `bg-navy`, `text-muted`, `text-ink`, `border-border`, `bg-page`, `bg-surface`, `text-success` ...) keep working. Grep for `--vb-` and replace any direct `var(--vb-*)` uses with `var(--color-*)`. Body moves from 15px to 14px for app density; marketing pages set `text-md` (16px) on their wrapper.

### 2.3 Usage rules
- Borders: 1px `border` on panels/dividers; 1px `border-strong` on inputs and secondary buttons; 2px only for focus and active indicators.
- Shadows: cards none; dropdowns/popovers `shadow-md`; dialogs and toasts `shadow-lg`; segmented active item `shadow-xs`.
- Spacing: inside controls 8/12; card padding 16 (mobile) / 20 (desktop); gap between cards 16; between page sections 24-32; page gutter 16 (<768) / 24 (>=768) / 32 (>=1280).
- Numbers: every amount, percent, count and date in tables/KPIs uses `tabular`. PKR full: `PKR 12,450,000`; compact: `PKR 12.4M`, `PKR 1.2B` (international units only; do not mix lakh/crore). Negative: `-PKR 1.2M` in `text-danger`; positive deltas carry `+`. Unknown: "Not available" in `text-muted`, never `0`.
- Icons: lucide, 16px in UI, 20px in empty states, stroke 1.75, colour inherits text. No emoji.

---

## 3. Component specifications

All primitives live in `src/components/ui/*`. Sizes in px.

### 3.1 Buttons
| Variant | Default | Hover | Active | Disabled |
|---|---|---|---|---|
| primary | bg `primary`, white text, medium | bg `primary-hover` | bg `primary-active` | bg `#93B4F5`, white text, `cursor-not-allowed` |
| secondary | bg white, 1px `border-strong`, text `ink` | bg `hover` | bg `#E9EEF4` | text `faint` |
| ghost | transparent, text `ink-2` | bg `hover` | bg `#E9EEF4` | text `faint` |
| destructive | bg `danger`, white text | bg `danger-hover` | same | 50% opacity |
| destructive-secondary | white, 1px `danger-border`, text `danger` | bg `danger-bg` | same | 50% opacity |
| link | text `primary`, no container | underline | - | text `faint` |

- Sizes: `sm` h-8 px-3 text-sm gap-1.5; `md` h-9 px-3.5 text-base gap-2 (default); `lg` h-10 px-4 text-base (marketing/auth). Radius `md`. Icon 16px left of label. Icon-only: square, same height, `aria-label` required.
- Focus: `focus-visible:outline-2 outline-offset-2 outline-primary` (destructive uses `outline-danger`).
- Loading: width preserved, 16px spinner replaces leading icon, label becomes "Saving...", `aria-busy="true"`, disabled.
- Transition `background-color, border-color` over `duration-fast`. No transform, glow, gradient or pill radius.
- One primary per region. Irreversible actions open a confirm dialog naming the object: "Reject document 'NTN certificate'?".

### 3.2 Inputs, selects, form layout
- Input/select/textarea: h-9, px-3, text-base, bg white, 1px `border-strong`, radius `md`, placeholder `faint`. Hover border `#94A3B8`. Focus border `primary` + `ring-3 ring-primary/15`. Error border `danger` + `ring-danger/15`. Disabled bg `subtle`, text `muted`.
- Label above field: text-sm medium `ink-2`, mb-1.5. Mark "(optional)" in `muted` rather than starring required fields.
- Help text text-xs `muted` mt-1.5. Error text text-xs `danger` with 14px icon, linked via `aria-describedby`; field `aria-invalid="true"`.
- Addons (`PKR`, `%`, `years`): bg `subtle`, border-strong, text-sm muted. Numeric inputs right-aligned, `tabular`, `inputmode="decimal"`, thousands separators on blur.
- Checkbox/radio 16px, radius `sm`, checked bg `primary`. Toggle switch 32x18 for settings only.
- Layout: one column, max-w 640, for profile/settings; two columns at >=1024 only for short paired fields. Sections: title text-md semibold + description text-sm muted, separated by `border-t` and 24px padding.
- Long forms: sticky footer bar (bg white, border-t, py-3) with `Cancel` (secondary) and `Save changes` (primary) right-aligned; mobile full width stacked, primary first.
- Validate on blur and submit. On failed submit, focus the first invalid field; forms with more than 6 fields also get an error summary alert at the top.

### 3.3 Cards / panels
- `Panel`: bg white, 1px border, radius `lg`, no shadow. Header px-5 py-4 (mobile px-4): title text-md semibold, optional description text-sm muted, actions right (ghost sm). Body p-5. Optional footer `border-t` bg `subtle` px-5 py-3 for "View all".
- Do not nest panels; use dividers. If the content is a list, use a list or table, not a card grid.

### 3.4 KPI stat tiles
```
+-----------------------------------+
| Trust score                  (i)  |  text-sm muted; (i) tooltip explains formula
| 78 / 100                          |  text-xl semibold tabular; "/ 100" text-base muted
| +6 since last review   Jun 2026   |  delta text-sm success/danger with arrow; period text-xs muted
+-----------------------------------+
```
- Rows of 3-4 (2 per row at 390px). Panel p-4, min-h 104.
- Static values; no count-up animation, no icon circle, no sparkle. Optional 32px sparkline (`chart-1`, 1.5px, no axes) only with >= 6 data points.
- Unknown: "Not available" text-base muted plus reason ("Add FY2024 financials").
- Tiles representing a queue are links (hover bg `subtle`, focus outline).

### 3.5 Data tables
- Structure: Panel > toolbar (filters bar 3.11) > scroll container > table > pagination (3.12).
- Density: header h-9, text-sm medium `muted`, sentence case; rows h-10 default, h-8 compact toggle (admin), h-12 when the primary cell has two lines; cells px-3, first column pl-5.
- Header: bg `subtle`, `border-b`, `sticky top-0 z-10` in the scroll container (or `top-[var(--topbar-h)]` when the page scrolls).
- Rows: `border-b`, hover bg `hover`, selected bg `primary-subtle`. No zebra.
- Alignment: text left; numbers, currency, percent, dates right (`num`); headers match their column. Units in header ("Revenue (PKR)"), not every cell.
- Sorting: header is a button with 14px chevron, `aria-sort`; one sorted column.
- Primary cell: entity name link (`ink` medium, underline on hover) + optional text-xs muted secondary line.
- Row actions: max one visible ghost text action ("View") + overflow menu (32px icon button, `aria-label="Actions for {name}"`). Destructive items last, red, after a divider.
- Selection: 40px checkbox column; when any row is selected, the toolbar is replaced by a batch bar: "3 selected · Approve · Reject · Clear selection".
- Overflow: horizontal scroll with sticky first column below 1024.
- Mobile (<768): stacked list cards: name + one status on line 1, 2-3 metrics as label/value pairs in a 2-col grid, chevron to detail. Never shrink the table.
- States: 8 skeleton rows matching column widths; empty state inside the table body; inline error alert with Retry.

### 3.6 Tabs
- Underline tabs: h-10, text-base medium; inactive `muted`, hover `ink`, active `ink` + 2px `primary` bottom bar; container `border-b`. Optional count text-xs muted.
- Segmented control (view/period switch): bg `hover`, p-0.5, radius md; active item white + `shadow-xs`.
- `role="tablist"`, roving tabindex, arrow keys. Mobile: horizontal scroll, never wrap.

### 3.7 Badges (restrained)
- h-5, px-1.5, text-xs medium, radius `sm`, tinted bg + semantic text (success-bg / success). Neutral: bg `hover`, text `ink-2`. Dense tables may use a 6px dot + text instead.
- Status only. At most one badge per row/card. No "AI", "New", "Hot" badges.
- Map: Verified = success; Pending, In review = warning; Rejected, Flagged = danger; Draft, Not submitted = neutral; Tier A/B/C = neutral with tier letter.

### 3.8 Dialogs
- Overlay `rgb(15 23 42 / 0.45)`, no blur. Panel white, radius `xl`, `shadow-lg`; widths 480 (confirm) / 640 (form) / 880 (document preview); max-h 85vh, body scrolls.
- Header px-6 pt-5, title text-md semibold, close icon button. Footer px-6 py-4 `border-t`, buttons right-aligned (secondary then primary/destructive).
- Focus trap; initial focus on first field (Cancel for destructive); Escape closes; focus returns to trigger. `role="dialog" aria-modal="true" aria-labelledby`.
- Mobile: bottom sheet, full width, top radius 12.
- Motion: fade + 4px translate-y, `duration-slow`, `ease-standard`.

### 3.9 Toasts
- Bottom-right desktop, bottom-center mobile above safe area; max 3 stacked; width 360; white, border, radius lg, `shadow-lg`; 3px left bar in semantic colour; 16px icon; title text-sm medium, optional body and action ("Undo", "View").
- Success/info auto-dismiss after 5s (paused on hover/focus); errors persist. `role="status"`, errors `role="alert"`.
- Only for results of user actions. Page-load failures are inline.

### 3.10 Empty, loading, error states
- Empty: centered, max-w 360: 20px outline icon in `faint` (no illustrations), title text-base medium, one sentence text-sm muted, one action ("Upload document"). Filtered empty: "No businesses match these filters" + `Clear filters`.
- Skeleton: bg `skeleton`, radius sm; pulse opacity 1 to 0.6 over 1.2s (static under reduced motion). Shapes mirror content. Delay 150ms before showing.
- Error: inline alert (danger-bg, danger-border, 16px icon), title "Could not load recommendations", reason, `Retry` secondary sm. Offline: "You appear to be offline. Changes will not be saved." 401/403/404 pages: page-header style, one sentence, link to Overview.
- Submitting: button loading, form disabled, data stays visible.

### 3.11 Filters bar
- Left: search input w-64 with 16px icon ("Search businesses"); filter buttons secondary sm with chevrons (Sector, Stage, Ticket size, City, Verification); `More filters` opens a right drawer (w 400). Right: sort select, view toggle, `Export` (secondary).
- Applied filters as removable chips (h-6, bg `hover`, text-sm, remove button `aria-label="Remove filter Sector: Fintech"`) plus `Clear all`. Result count "128 businesses" text-sm muted tabular.
- State synced to URL query (nuqs). Mobile: full-width search + `Filters (3)` button opening a full-screen sheet with `Reset` / `Apply` footer.

### 3.12 Pagination
- Below table, `border-t`, h-12, px-4. Left: "Showing 21-40 of 128" text-sm muted tabular. Right: rows-per-page (10/20/50), `Previous` / `Next` secondary sm, page numbers on desktop (max 7 with ellipsis).
- Mobile: `Previous` · "Page 2 of 7" · `Next`. Feeds/messages use a `Load more` button.

### 3.13 Sidebar
- Width 248 / collapsed 64, bg `navy`, `border-r navy-border`, full height. Collapse toggle at the bottom, persisted in localStorage, >=1024 only. Below 1024: off-canvas drawer w 280 with overlay, focus-trapped, closes on route change and Escape.
- Top: h-14 px-4 wordmark (text, no gradient logo). Section labels text-xs medium uppercase tracking-wide `navy-label`, mt-6 mb-1 px-3; collapsed shows a 1px divider instead.
- Groups (labels from MasterPrompt Phase 5):
  - Business: Overview · **Profile**: Business Profile, Financial Records, Version History · **Trust**: Document Verification, Fundability Report, Ratings and Reviews · **Growth**: Discover Investors, Predictive Analytics · **Communication**: Messages, AI Assistant · bottom: Settings.
  - Investor: Overview · **Deal flow**: Recommendations, Discover Businesses, Compare Businesses · **Profile**: Investment Preferences, Portfolio Showcase, Reviews · **Communication**: Messages, AI Assistant · bottom: Settings.
  - Admin: Overview · **People**: Users, Businesses, Investors · **Trust and safety**: Document Verification, Fraud Alerts, Review Moderation, Audit Logs · **Insights**: Platform Analytics, AI Assistant · bottom: Settings.
- Item: h-9 (h-11 in mobile drawer), px-3, gap-3, radius md, 16px icon, text-base `navy-text`. Hover bg `navy-hover`, white. Active: bg `navy-active`, white medium, 3px `primary` left indicator (absolute, inset-y-1.5, rounded), `aria-current="page"`. Counts (unread, pending) right-aligned text-xs tabular `navy-label`. Collapsed: icon only, tooltip with label on hover and focus.

### 3.14 Top bar
- h-14, bg white, `border-b`, `sticky top-0 z-20`, px-4 / px-6. Left: menu button (<1024), breadcrumbs (>=768).
- Search: w-80 at >=1024, placeholder "Search businesses, investors, messages", `Ctrl K` hint (kbd text-xs, border, radius sm). Mobile: icon opening full-screen search.
- Notifications: icon button with count (min-w-4 h-4, text-[10px], bg `danger`, white, "9+"). Popover 380 wide, `shadow-md`: header "Notifications" + `Mark all as read`; unread items have 6px primary dot and bg `primary-subtle`; footer `View all`.
- Account: 32px initials avatar (bg navy, white) + name/role at >=640; menu: Profile, Settings, Help, divider, Log out. `aria-haspopup="menu"`, arrow-key navigation.

### 3.15 Breadcrumbs
- text-sm; ancestors `muted` links; separator 14px chevron `faint`; current `ink` medium with `aria-current="page"`. Only at depth >= 2 (Discover / Acme Foods). Collapse middle items to `...` when narrow. `nav aria-label="Breadcrumb"`.

### 3.16 Page header
```
Discover / Acme Foods Pvt Ltd                                   (breadcrumb, optional)
Acme Foods Pvt Ltd  [Verified]           (Message) (Add to compare)  [Save business]
Food processing · Lahore · Updated 3 Jun 2026                   (text-sm muted meta)
Overview | Financials | Documents | Reviews                     (tabs, optional)
```
- Title text-lg semibold (max 24px). Meta one line. Actions right, max one primary; mobile: actions under title, extras in overflow menu.
- pt-6 pb-5; content max-w `container-content`, centered with gutters.

---

## 4. Page layouts

Legend: `[Btn]` primary, `(Btn)` secondary/ghost, `{...}` input, `|||` chart, `===` table.

### 4.1 Public homepage `/`
```
+------------------------------------------------------------------------------------------+
| VentureBridge  For Businesses  For Investors  How it works  About  FAQ   (Log in) [Create account] |
+------------------------------------------------------------------------------------------+
| Investment discovery for Pakistani SMEs and investors    +------------------------------+ |
| Verified business profiles, year-wise financials and      | Real product screenshot:     | |
| explainable matching in one place.                        | investor recommendations     | |
| [Register your business]  (Register as investor)          | (border, radius 8, shadow-md)| |
| VentureBridge does not guarantee funding or returns.      +------------------------------+ |
+------------------------------------------------------------------------------------------+
| How it works: 1 Create profile -> 2 Submit documents for verification -> 3 Review matches |
+------------------------------------------------------------------------------------------+
| Alternating feature rows (not a 6-card grid):                                            |
|  Document verification: OCR checks and trust score          [verification screenshot]   |
|  [recommendation screenshot]       Explainable matching: reasons shown for each match    |
|  Financial analytics: year-wise records and ratios           [chart screenshot]          |
+------------------------------------------------------------------------------------------+
| For businesses: 4 concrete bullets (Learn more) | For investors: 4 bullets (Learn more)   |
+------------------------------------------------------------------------------------------+
| Security and privacy: encrypted storage, role-based access, audit logs, data retention   |
+------------------------------------------------------------------------------------------+
| FAQ: 6 accordion items                              | Questions? (Contact us)             |
+------------------------------------------------------------------------------------------+
| Footer: Product · For businesses · For investors · Company · Legal       (c) 2026        |
+------------------------------------------------------------------------------------------+
```
Section padding 80 desktop / 48 mobile; H1 44/52 desktop, 30/38 mobile; body 16px; sections alternate white / page bg. No gradients, fake stats or invented testimonials.

### 4.2 Login / register `/login`, `/register`
```
+-------------------------------+--------------------------------------------+
| navy panel (>=1024 only)      |  VentureBridge                             |
| One-line value statement      |  Log in to your account                    |
| 3 factual bullets             |  Email     {...........................}   |
| no illustration               |  Password  {......................} (Show) |
|                               |  [ ] Keep me signed in    Forgot password? |
|                               |  [Log in .............................]    |
|                               |  New to VentureBridge? Create account      |
+-------------------------------+--------------------------------------------+
```
Form column max-w 400. Register: role choice as two radio cards (Business / Investor; selected = `primary` border + `primary-subtle`), then fields; live password rule checklist text-xs. 390px: navy panel hidden, 16px gutters.

### 4.3 Business overview `/dashboard` (business role)
```
+--------+---------------------------------------------------------------------------+
| NAV    | (=) Overview          {Search ...  Ctrl K}                 (bell) (AV) Name |
| navy   +---------------------------------------------------------------------------+
|        | Overview                               (Update financials) [Upload document] |
|        | Acme Foods Pvt Ltd · Profile 80% complete                                 |
|        | ! 2 documents need to be re-uploaded.                         Review ->   |
|        | [Trust score 78/100] [Fundability B] [Profile views 30d 142] [Matches 12] |
|        | +---- Revenue and net profit (PKR, FY) ---------+ +--- Next steps -------+ |
|        | | |||  FY2021 - FY2025       (Chart | Table)   | | [ ] Add FY2025 data   | |
|        | |                                               | | [x] NTN verified      | |
|        | +-----------------------------------------------+ +-----------------------+ |
|        | +---- Interested investors ======== (View all) -+ +--- Recent messages ---+ |
|        | | Name | Type | Ticket size | Match | (View)    | | 3 latest threads      | |
|        | +-----------------------------------------------+ +-----------------------+ |
+--------+---------------------------------------------------------------------------+
```
12-col grid, gap 16; main 8 / side 4 at >=1280, stacked below.

### 4.4 Investor recommendations `/dashboard/recommendations`
```
Recommendations                                   Updated 2 hours ago   (Refresh)
Based on: Fintech, Agriculture · PKR 5M-25M · Lahore, Karachi   (Edit preferences)
For you (24) | Saved (6) | Dismissed
+--------------------------------------------------------------------------------+
| [ ] Acme Foods Pvt Ltd [Verified]                  Match 86% ====--   [View]  |
|     Food processing · Lahore · Seed · Seeking PKR 15.0M                        |
|     Why: sector match · ticket within range · revenue +32% YoY · trust 78      |
|     Revenue FY25 PKR 48.2M    Net margin 9.1%    Trust 78/100   (Save) (...)   |
+--------------------------------------------------------------------------------+
| next recommendation ...                                                        |
+--------------------------------------------------------------------------------+
Sticky tray when selected: "2 of 4 selected for comparison"      (Clear) [Compare]
```
One panel with divided rows, not a card grid. Match shown as text + 48px thin bar (no ring gauge). Reasons as plain text, max 4.

### 4.5 Discover `/dashboard/discover` (businesses) and `/dashboard/investors` (investors)
```
Discover businesses                                                    (Export CSV)
{Search businesses} (Sector v) (Stage v) (Ticket size v) (City v) (Verified v) (More filters)
Sector: Fintech x   City: Lahore x   Clear all                128 businesses  Sort (Match v)
+========================================================================================+
| [ ] Business       | Sector | City   | Stage | Revenue FY25 (PKR) | Growth | Trust | Status   |   |
| [ ] Acme Foods     | Food   | Lahore | Seed  |         48,200,000 | +32.0% |    78 | Verified |...|
+========================================================================================+
Showing 1-20 of 128                               Rows 20 v   (Previous) 1 2 3 ... 7 (Next)
```
Table default, segmented toggle to cards (2-3 columns at >=1024). Investor list columns: Name, Type, Ticket size, Sectors, Cities, Match.

### 4.6 Compare businesses `/dashboard/compare`
```
Compare businesses (3 of 4)                            (Add business) (Download PDF)
[ ] Show differences only
+----------------------+------------------+------------------+------------------+
| Metric (sticky)      | Acme Foods    x  | Beta Textiles x  | Gamma Tech    x  |
+----------------------+------------------+------------------+------------------+
| Overview                                                                       |
|   Sector             | Food             | Textiles         | Software         |
|   Funding sought     | PKR 15.0M        | PKR 40.0M        | PKR 8.0M         |
| Financials FY2025 (PKR)                                                        |
|   Revenue            |       48,200,000 |  120,500,000 Best|        9,800,000 |
|   Net margin         |        9.1% Best |             4.2% |            -3.5% |
|   Revenue growth YoY |            32.0% |            11.0% |      64.0% Best  |
| Trust                                                                           |
|   Trust score        |         78 / 100 |         65 / 100 |    Not available |
+----------------------+------------------+------------------+------------------+
Revenue by fiscal year: grouped bar chart (one colour per business, legend below)
```
"Best" = text-xs success label + semibold value (not colour alone). Columns min-w 200; sticky header and first column. 390px: segmented control to pick 2 businesses at once, metric column sticky.

### 4.7 Verification `/dashboard/verification` (business)
```
Document verification                                              [Upload document]
Trust score 78/100 · 4 of 6 required documents verified   ======----  (6px bar)
+==================================================================================+
| Document            | Status        | Uploaded    | OCR confidence | Actions       |
| NTN certificate     | Verified      | 2 Jun 2026  |          96.4% | (View) (...)  |
| SECP incorporation  | In review     | 5 Jun 2026  |  Not available | (View)        |
| Bank statement FY25 | Rejected      | 1 Jun 2026  |          41.0% | (Re-upload)   |
|   Reason: page 2 missing; image blurred                    (text-sm danger)       |
| Audited accounts    | Not submitted |           - |              - | (Upload)      |
+==================================================================================+
Side panel (>=1280): "How the trust score is calculated" - factors and weights.
```
Upload dialog: document type select, dropzone (dashed 1px `border-strong`, radius lg, h-40, "PDF, JPG or PNG up to 10 MB"), per-file progress, `Submit for verification`.

### 4.8 Messages `/dashboard/messages`, `/dashboard/messages/[conversationId]`
```
+---------------------------+----------------------------------------------------+
| Messages          (New)   | Acme Foods Pvt Ltd [Verified]   (View profile) ... |
| {Search conversations}    +----------------------------------------------------+
| All | Unread              |                       Today                        |
|| Acme Foods       10:42   |  +-------------------------+                       |
||  Sharing FY25 accounts.. |  | their message (bg hover) | 10:40               |
|  Beta Textiles  .  Mon    |                  +---------------------------+     |
|   Can we schedule a call  |            10:42 | my message (primary, white)|     |
|                           |                  +---------------------------+ Read|
|                           +----------------------------------------------------+
|                           | (Attach) {Write a message...}               [Send] |
+---------------------------+----------------------------------------------------+
```
List w-80 `border-r`; selected = `primary-subtle` + 2px primary left bar; unread = semibold name + 8px dot. Bubbles max 70% width, radius 8 (4 on sender corner). Enter sends, Shift+Enter new line. 390px: `/messages` shows the list only; `/messages/[id]` full screen with back button; composer sticky at bottom.

### 4.9 Analytics `/dashboard/analytics` (also admin analytics)
```
Predictive analytics                       Period (FY2021-FY2025 v)   (Download report)
[Revenue CAGR 24.1%] [Avg net margin 7.8%] [Projected FY26 revenue PKR 58.4M] [Confidence: Medium]
+---- Revenue: actual vs projected (PKR, millions) ----------+ +--- Key ratios FY25 ---+
| |||  solid actual, dashed projection, 8% band             | | Current ratio   1.60  |
|                                       (Chart | Table)     | | Debt / equity   0.80  |
+------------------------------------------------------------+ +-----------------------+
+---- Expenses FY25 (horizontal bars, sorted) ---+ +---- Net cash flow by FY (+/- bars) ---+
Method: linear regression on 5 fiscal years. Projections are estimates, not financial advice.
```

### 4.10 Admin overview `/dashboard/admin`
```
Overview                                                             6 Dec 2026
[Pending verifications 23 · oldest 3d ->] [Open fraud alerts 4 ->] [New users 7d 112] [Flagged reviews 6 ->]
+---- Verification queue, oldest first ========== (View all) -+ +--- Service status ----+
| Business | Document | Submitted | Waiting | OCR % | (Review)  | | API      Operational  |
+-------------------------------------------------------------+ | OCR      Degraded     |
+---- Sign-ups by role, last 30 days (stacked bars) ----------+ +--- Recent audit log --+
```

### 4.11 Admin verification queue `/dashboard/admin/verification`
```
Document verification       Pending (23) | In review (5) | Approved | Rejected
{Search} (Document type v) (Waiting > 48h) (OCR < 60%)                Sort (Oldest first v)
+====================================+-----------------------------------------------+
| [ ] Business     | Doc  | Waiting  | NTN certificate · Acme Foods Pvt Ltd           |
|>[ ] Acme Foods   | NTN  |   3d 2h  | +---------------------+ Extracted fields        |
|  [ ] Beta Textile| SECP |   2d 5h  | | document preview    | NTN   1234567-8  Match  |
|  ...                               | | zoom · page 1 of 2  | Name  Acme Foods Match  |
|                                    | +---------------------+ Date  2019-04-01 Mismatch|
|                                    | OCR confidence 96.4%   Fraud signals: none      |
|                                    | Reviewer note {..................}             |
|                                    | (Reject) (Request re-upload)        [Approve]   |
+====================================+-----------------------------------------------+
```
Split 40/60 at >=1280; J/K moves between items. Below 1280 the detail opens as its own page. Reject requires a reason select + note; mismatches labelled with text, not colour only.

### 4.12 Mobile adaptations (390px)
```
+------------------------------+    +------------------------------+
| (=) Overview     (Q)(bell)(AV)|    | (=) Discover     (Q)(bell)  |
+------------------------------+    +------------------------------+
| Overview                     |    | {Search businesses.........} |
| Acme Foods · 80% complete    |    | (Filters 3)      Sort Match v|
| [Upload document] full width |    | 128 businesses               |
| +------------+-------------+ |    | +--------------------------+ |
| | Trust 78   | Fundab. B   | |    | | Acme Foods      Verified | |
| +------------+-------------+ |    | | Food · Lahore · Seed     | |
| | Views 142  | Matches 12  | |    | | Revenue    PKR 48.2M     | |
| +------------+-------------+ |    | | Growth     +32.0%      > | |
| Revenue chart, h-200         |    | +--------------------------+ |
| Next steps list              |    | (Load more)                  |
+------------------------------+    +------------------------------+
```
- Gutter 16; top bar with menu, title, search icon, bell, avatar; sidebar becomes drawer (no bottom tab bar: too many destinations).
- KPI tiles 2 per row; charts h-200, legend below, max 5 x ticks; tables become list cards; dialogs become bottom sheets; one full-width primary action, others in overflow; touch targets >= 40x40.

---

## 5. Chart guidelines (chart.js 4)

Register once in `src/lib/charts/setup.ts`:
```ts
import { Chart } from "chart.js";

const reduce = typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

Chart.defaults.font.family = "Inter, ui-sans-serif, system-ui, sans-serif";
Chart.defaults.font.size = 12;
Chart.defaults.color = "#5B6B80";          // ticks and legend text, 5.4:1
Chart.defaults.borderColor = "#EEF2F6";    // gridlines
Chart.defaults.maintainAspectRatio = false; // parent sets height: 240-320 desktop, 200 mobile
Chart.defaults.animation = reduce ? false : { duration: 250 };
Chart.defaults.plugins.legend.position = "bottom";
Chart.defaults.plugins.legend.align = "start";
Object.assign(Chart.defaults.plugins.legend.labels, { boxWidth: 8, boxHeight: 8, usePointStyle: true, padding: 16 });
Object.assign(Chart.defaults.plugins.tooltip, {
  backgroundColor: "#17212F", titleColor: "#FFFFFF", bodyColor: "#E2E8F0",
  padding: 10, cornerRadius: 6, boxWidth: 8, boxHeight: 8, usePointStyle: true,
  mode: "index", intersect: false,
});

export const SERIES = ["#2563EB", "#0F766E", "#B45309", "#BE185D", "#475569"] as const;
export const DASHES = [[], [6, 4], [2, 3], [10, 3, 2, 3], [1, 2]] as const;

export const pkr = (v: number, compact = false) =>
  "PKR " + new Intl.NumberFormat("en-PK", compact
    ? { notation: "compact", maximumFractionDigits: 1 }
    : { maximumFractionDigits: 0 }).format(v);
```
Rules:
- Line: `borderWidth: 2`, `tension: 0` (max 0.2), `pointRadius: 0`, `pointHoverRadius: 4`; series i uses `SERIES[i]` and `DASHES[i]` so series differ without colour. Projections dashed with 8% alpha band. Max 5 series.
- Bar: `borderRadius: 2`, `maxBarThickness: 32`, `categoryPercentage: 0.7`, `barPercentage: 0.9`. Single-series bars use `chart-1` only. Negative values `#C24141`. Long category names: horizontal bars sorted descending. Bars start at 0.
- Pie/donut: avoid. If used: <= 5 slices, `cutout: "70%"`, 2px white separators, values in legend.
- Grid/axes: `scales.x.grid.display = false`; `scales.y.border.display = false`; x axis line `#CBD5E1`; `ticks.maxTicksLimit` 5 (y) and 6 (x; 5 on mobile).
- Units: in the panel title or axis title ("Revenue (PKR, millions)"). Tick callback uses compact (`PKR 12.4M`, `45%`), fiscal years as `FY2025`. Tooltip shows full value (`PKR 12,450,000`) with period; percentages one decimal.
- Title lives in the HTML panel header, not chart.js; optional one-line takeaway beneath ("Revenue grew 32% in FY2025").
- Accessibility: `<canvas role="img" aria-label="Revenue by fiscal year, FY2021 to FY2025, rising from PKR 18.1M to PKR 48.2M">`. Every chart panel has a `Chart | Table` segmented toggle rendering an HTML table with caption, `th scope`, right-aligned tabular values. Admin analytics adds CSV download.
- No decorative charts: fewer than 3 real data points shows "Insufficient data: add at least 3 fiscal years" instead.

---

## 6. Per-page checklist (routes in `src/app`)

| Route | Patterns to apply |
|---|---|
| `(marketing)/page.tsx` | 4.1; real screenshots; alternating feature rows; FAQ accordion; disclaimers; no fake stats/testimonials. |
| `(marketing)/for-businesses`, `for-investors` | Page header, 3-4 feature rows, numbered steps, one CTA pair. |
| `(marketing)/how-it-works` | Numbered steps (vertical on mobile); verification and matching explained; link to FAQ. |
| `(marketing)/about`, `privacy`, `terms` | `content-page.tsx`, prose max-w 720, 16/26 text, h2 20px semibold. |
| `(marketing)/faq` | Accordion with `aria-expanded`, grouped by audience. |
| `(marketing)/contact` | Form rules 3.2; success toast; inline errors. |
| `(marketing)/explore` | Public discover: filters bar 3.11 + card list; detail gated behind login prompt. |
| `(auth)/login`, `register`, `forgot-password`, `reset-password` | 4.2; form 3.2; button loading; error alert; password checklist. |
| `(platform)/dashboard/page.tsx` | Business 4.3; Investor: KPI row + recommendations list (4.4 rows) + recent messages; Admin 4.10. |
| `dashboard/business-profile` | Sectioned form 3.2, sticky save bar, completeness in page header. |
| `dashboard/financials` | Year-wise table 3.5 (FY columns right-aligned, unit in header), add/edit dialog 3.8, chart section 5. |
| `dashboard/versions` | Version table (date, editor, summary) + compare view; "Current" neutral badge. |
| `dashboard/verification` | 4.7; upload dialog; inline rejection reasons; trust score explanation. |
| `dashboard/fundability-report` | Page header + `Download report`; KPI tiles; factor table with weights; method note. |
| `dashboard/analytics` | 4.9; Chart/Table toggle; insufficient-data states. |
| `dashboard/investors` | 4.5 investor columns; match column; mobile card list. |
| `dashboard/recommendations` | 4.4; explanations; compare tray; refresh timestamp. |
| `dashboard/discover` | 4.5; URL-synced filters; table default with card toggle. |
| `dashboard/businesses/[id]` | Page header 3.16 with breadcrumb and tabs; KPI tiles; charts; Message / Add to compare. |
| `dashboard/compare` | 4.6; sticky metric column; "Best" labels; differences-only toggle. |
| `dashboard/investor-profile` | Preferences form: sector multi-select, PKR ticket range addons, cities; sticky save. |
| `dashboard/portfolio` | Portfolio table/list; empty state with `Add company`. |
| `dashboard/messages`, `messages/[conversationId]` | 4.8 two-panel; mobile route split. |
| `dashboard/reviews` | List with numeric rating "4.5 / 5" (stars secondary), filters, `Report` action. |
| `dashboard/assistant` | Thread layout as 4.8; no robot art or sparkle icons; text-xs disclaimer. |
| `dashboard/notifications` | Unread/All tabs, grouped by date, mark as read, pagination 3.12. |
| `dashboard/settings` | Left sub-nav (Account, Security, Notifications) + sectioned forms; danger zone panel with confirm dialog. |
| `dashboard/admin/page.tsx` | 4.10. |
| `dashboard/admin/verification` | 4.11 split review. |
| `dashboard/admin/users`, `businesses`, `investors` | Dense tables 3.5 with compact toggle, batch bar, status badge, row overflow (Suspend, Reset password). |
| `dashboard/admin/fraud` | Table sorted by severity; severity badge; detail drawer with signals; Resolve/Dismiss with note. |
| `dashboard/admin/moderation` | Queue list + preview panel; Approve/Remove with reason. |
| `dashboard/admin/audit` | Read-only compact table: timestamp (tabular), actor, action, target, IP; date-range filter; CSV export. |
| `dashboard/admin/analytics` | 4.9 patterns; sign-ups, verifications, matches; table and CSV alternatives. |
| `components/layout/app-shell.tsx` | Sidebar 3.13 (groups, active bar, counts, persisted collapse), top bar 3.14, breadcrumbs 3.15. |
| `components/layout/marketing-header.tsx`, `marketing-footer.tsx` | h-16 white header, border-b, links text-base `ink-2`, `Log in` ghost + `Create account` primary; mobile drawer; 4-column footer. |
| `components/layout/content-page.tsx` | Prose width 720, heading scale 2.2. |
| `src/app/globals.css` | Replace with 2.2; remove `--vb-*` references. |

Acceptance checks for every page: all states in 3.10; unknown values show "Not available"; numbers tabular and right-aligned; one primary button per region; visible focus; layouts verified at 360, 390, 768, 1280 and 1920; text contrast at least 4.5:1; reduced motion respected.
