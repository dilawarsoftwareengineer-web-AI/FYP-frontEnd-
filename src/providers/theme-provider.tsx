"use client";

import Link from "next/link";
import { Theme } from "@astryxdesign/core/theme";
import { LinkProvider } from "@astryxdesign/core/Link";
import { venturebridgeTheme } from "@/theme/venturebridge.js";
import { useColorMode } from "@/lib/color-mode";

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  // Every page follows the device until the visitor picks light or dark.
  const { choice } = useColorMode();
  return (
    <Theme theme={venturebridgeTheme} mode={choice ?? "system"}>
      <LinkProvider component={Link}>{children}</LinkProvider>
    </Theme>
  );
}
