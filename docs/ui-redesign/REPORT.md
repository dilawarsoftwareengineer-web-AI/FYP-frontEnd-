# Redesign report

Branch `feature/ui-redesign`. Presentation only. Not merged into `main`.

## Screens changed
- Shell: side and top navigation, account menu, light and dark themes.
- Sign-in, registration, forgot and reset password: plain split layout.
- Business: overview, verification, profile (section list), predictions, assistant, investor directory.
- Investor: business detail split into Overview, Financials, Verification, Predictions and Reviews.
- Messages: conversation list, unlock and reset screens, and the thread (Astryx Chat, List, Avatar, StatusDot).
  Encryption, passphrase warnings and real-time behaviour are unchanged.
- Admin: verification queue and detail no longer scroll sideways.
- Every other signed-in screen picks up the new tokens and shared controls.
- Public marketing pages were not redesigned.

Screenshots: `before/` and `after/` (1440, 768 and 390px; `after/` has light and dark).

## Astryx and native controls
Astryx: AppShell, SideNav, TopNav, Theme, Banner, EmptyState, Badge, Button, Card, Dialog, TabList,
SegmentedControl, Table, TextInput, TextArea, DropdownMenu (account menu), Markdown, Chat (message list
and bubbles), List, Avatar, StatusDot, Skeleton.

Still native, restyled with the same tokens:
- Selects, checkboxes and radios: native controls work well on phones and with the forms' validation focus.
- Number, date and file fields, fields with a "PKR" prefix, and the sign-in fields: TextInput cannot hold
  them, or the sign-in form reads uncontrolled inputs on purpose.
- Links styled as buttons, the notification panel, toasts (sonner), breadcrumbs and pagination: the
  Astryx versions would change their phone layout or behaviour.
- The chat message box: ChatComposer clears the text as soon as it is submitted, so a failed send would
  lose what was typed.

## Packages
`@astryxdesign/core` 0.7.36, `@astryxdesign/theme-neutral` 0.7.36, `@astryxdesign/cli` 0.7.36 (development),
`@stylexjs/stylex` 0.19.2. The Astryx CLI needs Node 22.13 or later.

## Test results
See [TEST_RESULTS_2026-12-27.md](../TEST_RESULTS_2026-12-27.md) for commands, dates, message delivery times and what was not run.

## Open issues
1. The overview checklist ticks "Upload at least three verification documents" for any three document
   types. The Verified badge needs the registration certificate, NTN certificate and CNIC specifically,
   while the CNIC card reads "Required where applicable". Needs a decision; logic unchanged.
2. The sector list in the frontend does not match the values already stored or the model's list
   (for example "Healthcare" against "healthtech"). The stored value now displays; the list is unchanged.
3. Businesses that are not verified get a 403 from the investor directory (rule BR-7). The screen now says
   why; the browser still logs the 403.
4. A few wide tables (financial records, prediction history) scroll inside their own panel on phones.
5. On phones the sticky save bar on the business profile covers part of the form (also before).
6. An automated accessibility or contrast audit was not run. WebKit is not Safari.
7. The old design spec (navy sidebar, second font, pill buttons) is superseded by the redesign brief.

## Data the design could not show
Nothing was filled with sample or calculated values. Where the API has no value the screen says "Not available".
