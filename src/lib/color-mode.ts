"use client";

import { useSyncExternalStore } from "react";
import { COLOR_MODE_KEY } from "@/lib/color-mode-script";

/** The visitor's explicit light or dark choice. Without one the website follows the device. */
export type ColorMode = "light" | "dark";

const listeners = new Set<() => void>();
let memory: ColorMode | null = null; // used when storage is unavailable

function choice(): ColorMode | null {
  try {
    const stored = localStorage.getItem(COLOR_MODE_KEY);
    return stored === "light" || stored === "dark" ? stored : memory;
  } catch {
    return memory;
  }
}

const deviceQuery = () => (typeof window.matchMedia === "function" ? window.matchMedia("(prefers-color-scheme: dark)") : null);

function subscribe(onChange: () => void) {
  const media = deviceQuery();
  listeners.add(onChange);
  media?.addEventListener("change", onChange);
  window.addEventListener("storage", onChange);
  return () => {
    listeners.delete(onChange);
    media?.removeEventListener("change", onChange);
    window.removeEventListener("storage", onChange);
  };
}

export function setColorMode(mode: ColorMode): void {
  memory = mode;
  try {
    localStorage.setItem(COLOR_MODE_KEY, mode);
  } catch {
    /* kept for this visit only */
  }
  document.documentElement.dataset.theme = mode;
  listeners.forEach((l) => l());
}

export function useColorMode(): { choice: ColorMode | null; mode: ColorMode } {
  const chosen = useSyncExternalStore(subscribe, choice, () => null);
  const device = useSyncExternalStore<ColorMode>(subscribe, () => (deviceQuery()?.matches ? "dark" : "light"), () => "light");
  return { choice: chosen, mode: chosen ?? device };
}
