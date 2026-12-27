"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Theme } from "@astryxdesign/core/theme";
import { LinkProvider } from "@astryxdesign/core/Link";
import { venturebridgeTheme } from "@/theme/venturebridge.js";

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const dashboard = usePathname()?.startsWith("/dashboard") ?? false;
  return (
    <Theme theme={venturebridgeTheme} mode={dashboard ? "system" : "light"}>
      <LinkProvider component={Link}>{children}</LinkProvider>
    </Theme>
  );
}
