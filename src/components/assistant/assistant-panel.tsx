"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Sparkles } from "lucide-react";
import { Dialog } from "@/components/ui/dialog";
import { AssistantChat } from "./assistant-chat";

/** The assistant over the current page, so a score or a match can be asked about without leaving it. */
export function AssistantPanel() {
  const [open, setOpen] = useState(false);
  const pathname = usePathname();
  // Reaching another page (including the full assistant) closes the panel.
  const [seen, setSeen] = useState(pathname);
  if (seen !== pathname) {
    setSeen(pathname);
    setOpen(false);
  }
  if (pathname === "/dashboard/assistant") return null;
  return (
    <>
      <button type="button" aria-label="Open the assistant panel" onClick={() => setOpen(true)} className="inline-flex size-10 items-center justify-center rounded-md text-ai hover:bg-hover">
        <Sparkles className="size-5" strokeWidth={1.75} aria-hidden />
      </button>
      <Dialog open={open} onClose={() => setOpen(false)} size="form" title="Assistant" description={<Link href="/dashboard/assistant" className="text-primary hover:underline">Open the full page with your conversation history</Link>}>
        {open && <AssistantChat compact />}
      </Dialog>
    </>
  );
}
