import { defineTheme } from "@astryxdesign/core/theme";
import { neutralTheme } from "@astryxdesign/theme-neutral";

/**
 * VentureBridge: navy structure, emerald actions, Inter body and Plus Jakarta Sans headings.
 * Each pair is [light, dark]; dark mode uses layered navy surfaces.
 * After editing, rebuild: npm run theme:build
 */
export const venturebridgeTheme = defineTheme({
  name: "venturebridge",
  extends: neutralTheme,
  tokens: {
    "--color-accent": ["#047857", "#34d399"],
    "--color-on-accent": ["#ffffff", "#04261b"],
    "--color-accent-muted": ["#e4f5ee", "#123a33"],
    "--color-text-accent": ["#047857", "#5ee0ad"],
    "--color-icon-accent": ["#047857", "#5ee0ad"],

    "--color-background-body": ["#f7f9fc", "#0b172a"],
    "--color-background-surface": ["#ffffff", "#111f36"],
    "--color-background-card": ["#ffffff", "#111f36"],
    "--color-background-popover": ["#ffffff", "#172844"],
    "--color-background-muted": ["#eef2f8", "#182a46"],

    "--color-text-primary": ["#172033", "#e8eef7"],
    "--color-text-secondary": ["#526176", "#a9b7cc"],
    "--color-text-disabled": ["#8a96a8", "#64748b"],
    "--color-icon-primary": ["#172033", "#e8eef7"],
    "--color-icon-secondary": ["#526176", "#a9b7cc"],

    "--color-border": ["#17203319", "#c7d6ef1f"],
    "--color-border-emphasized": ["#cbd5e1", "#34496c"],
    "--color-border-control": ["#c2ccda", "#3d557b"],

    "--color-info": ["#2563eb", "#7aa7ff"],
    "--color-text-info": ["#1d4ed8", "#a8c5ff"],
    "--color-success": ["#047857", "#34d399"],
    "--color-success-muted": ["#e4f5ee", "#10352a"],
    "--color-text-success": ["#047857", "#6ee7b7"],
    "--color-text-warning": ["#b45309", "#fbbf24"],
    "--color-error": ["#dc2626", "#ff8a80"],
    "--color-text-error": ["#b91c1c", "#ffb4ab"],

    "--radius-element": "0.625rem",
    "--radius-container": "1rem",

    "--font-family-body": "var(--font-inter, ui-sans-serif), ui-sans-serif, system-ui, sans-serif",
    "--font-family-heading": "var(--font-jakarta, var(--font-inter, ui-sans-serif)), ui-sans-serif, system-ui, sans-serif",
  },
});
