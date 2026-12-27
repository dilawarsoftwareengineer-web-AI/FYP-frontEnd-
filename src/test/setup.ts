import "@testing-library/jest-dom/vitest";
import { afterEach } from "vitest";
import { cleanup } from "@testing-library/react";

afterEach(() => cleanup());

// Astryx announcers live on document.body, outside the tree that cleanup() unmounts.
afterEach(() => {
  if (typeof document !== "undefined") document.querySelectorAll("[data-astryx-live-region]").forEach((n) => n.remove());
});
