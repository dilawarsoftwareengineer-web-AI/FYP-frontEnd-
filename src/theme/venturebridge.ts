import { defineTheme } from "@astryxdesign/core/theme";
import { neutralTheme } from "@astryxdesign/theme-neutral";

/**
 * The neutral theme with VentureBridge's violet as the one accent, in Inter.
 * After editing, rebuild: npm run theme:build
 */
export const venturebridgeTheme = defineTheme({
  name: "venturebridge",
  extends: neutralTheme,
  tokens: {
    "--color-accent": ["#5824a8", "#b79af0"],
    "--color-on-accent": ["#ffffff", "#160b2e"],
    "--color-accent-muted": ["#f1eafc", "#2e2247"],
    "--color-text-accent": ["#5824a8", "#c3abf5"],
    "--color-icon-accent": ["#5824a8", "#c3abf5"],
    "--font-family-body": "var(--font-inter, ui-sans-serif), ui-sans-serif, system-ui, sans-serif",
    "--font-family-heading": "var(--font-inter, ui-sans-serif), ui-sans-serif, system-ui, sans-serif",
  },
});
