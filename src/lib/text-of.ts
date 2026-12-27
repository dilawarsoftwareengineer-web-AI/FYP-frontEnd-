import { isValidElement, type ReactNode } from "react";

/** The text inside a node, for Astryx controls that need their accessible name as a string. */
export function textOf(node: ReactNode): string {
  if (typeof node === "string" || typeof node === "number") return String(node);
  if (Array.isArray(node)) return node.map(textOf).join("").replace(/\s+/g, " ");
  if (isValidElement<{ children?: ReactNode }>(node)) return textOf(node.props.children);
  return "";
}
