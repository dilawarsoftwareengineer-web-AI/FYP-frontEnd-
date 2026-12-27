# UI audit

Stack: Next.js 16.5 (App Router), React 19.3, TypeScript, Tailwind CSS 4, TanStack Query, Chart.js. React 19 meets the Astryx requirement. Chart.js stays, because Astryx chart packages are canary releases.

Baseline: 76 frontend tests, 823 backend tests (2 skipped) and the production build passed. No screen scrolled sideways on load at 1440, 768 or 390px.

| Screen | Problem | Fix | Priority | Status |
|---|---|---|---|---|
| All dashboard | No dark mode | Theme with light and dark, following the OS | High | Done |
| All dashboard | Colours defined as hex values in the app, separate from any design system | App colour names point at theme tokens | High | Done |
| All dashboard | Custom sidebar and drawer code | Astryx AppShell and SideNav | High | Done |
| All | Two typefaces, pill buttons and mixed radii | One typeface; theme radius | Medium | Done |
| Business overview | Tier shown before the funding prediction | Reordered | Low | Done |
| Business verification | No summary of completion | "N of 7 documents uploaded" | Medium | Done |
| Mobile menu, 390px | Menu button and navigation rows were 32px tall; the brief asks for 44px | 44px minimum below 768px for the menu, navigation rows, header buttons and buttons | High | Done |
| Business overview, 390px | Revenue chart looked blank in captures | Not an app fault: the capture script photographed the chart mid-redraw. Script now waits | Medium | Closed |
| Admin verification, 1440px | Document table scrolls sideways inside the detail panel | Table-inbox layout | High | Open (admin group) |
| Business investor pages | 403 for businesses that are not verified (rule BR-7); the list showed a generic error | Say why and link to verification. The browser still logs the 403 | Medium | Done |
| Admin, investor and remaining business screens | Old component styling on the new tokens | Screen-group passes | Medium | Open |
| Sign-in and public pages | Gradient brand backgrounds; light only | Sign-in group | Medium | Open |

## Where the existing design spec differs

`docs/design/DESIGN_SPEC.md` describes a navy sidebar, a second display typeface and pill buttons. The redesign brief asks for a neutral theme, one typeface and one radius. The pilot follows the brief.

## Elements built with Astryx so far

AppShell, SideNav, TopNav, Banner, EmptyState, Badge and the theme. Buttons, cards, inputs, dialogs, tables and the account and notification menus keep their existing code, restyled through theme tokens.
