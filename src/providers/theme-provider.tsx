"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Theme } from "@astryxdesign/core/theme";
import { LinkProvider } from "@astryxdesign/core/Link";
import { venturebridgeTheme } from "@/theme/venturebridge.js";

const FOLLOWS_DEVICE = ["/dashboard", "/login", "/register", "/forgot-password", "/reset-password"];

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const path = usePathname() ?? "";
  // The marketing pages are designed for light only; the app and sign-in screens follow the device.
  const followsDevice = FOLLOWS_DEVICE.some((p) => path.startsWith(p));
  return (
    <Theme theme={venturebridgeTheme} mode={followsDevice ? "system" : "light"}>
      <LinkProvider component={Link}>{children}</LinkProvider>
    </Theme>
  );
}
