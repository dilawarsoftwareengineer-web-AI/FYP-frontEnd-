"use client";

import { useState } from "react";
import { Check, Circle } from "lucide-react";
import { Input, type InputProps } from "@/components/ui/input";
import { cn } from "@/lib/utils";

/** Password input with a Show/Hide toggle aligned to the label row (DESIGN_SPEC 4.2). */
export function PasswordField(props: Omit<InputProps, "type" | "suffix">) {
  const [show, setShow] = useState(false);
  return (
    <div className="relative">
      <Input {...props} type={show ? "text" : "password"} />
      <div className="absolute top-0 right-0 flex items-center gap-3">
        <button
          type="button"
          onClick={() => setShow((s) => !s)}
          aria-pressed={show}
          aria-label={show ? "Hide password" : "Show password"}
          className="rounded px-1 text-sm font-medium text-primary hover:underline focus-visible:outline-2 focus-visible:outline-primary"
        >
          {show ? "Hide" : "Show"}
        </button>
      </div>
    </div>
  );
}

const RULES: [string, (pw: string) => boolean][] = [
  ["At least 8 characters", (pw) => pw.length >= 8],
  ["An uppercase letter", (pw) => /[A-Z]/.test(pw)],
  ["A lowercase letter", (pw) => /[a-z]/.test(pw)],
  ["A number", (pw) => /\d/.test(pw)],
  ["A symbol", (pw) => /[^A-Za-z0-9]/.test(pw)],
];

/** Live rule checklist, mirrors passwordIssues() in lib/utils. */
export function PasswordChecklist({ password, id }: { password: string; id?: string }) {
  return (
    <ul id={id} className="mt-2 grid grid-cols-1 gap-x-4 gap-y-1 sm:grid-cols-2" aria-label="Password requirements">
      {RULES.map(([label, ok]) => {
        const met = ok(password);
        const Icon = met ? Check : Circle;
        return (
          <li key={label} className={cn("flex items-center gap-1.5 text-xs", met ? "text-success" : "text-muted")}>
            <Icon className="size-3 shrink-0" strokeWidth={met ? 2.5 : 1.75} aria-hidden />
            {label}
            <span className="sr-only">{met ? "(met)" : "(not met)"}</span>
          </li>
        );
      })}
    </ul>
  );
}
