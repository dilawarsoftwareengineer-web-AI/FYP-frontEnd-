import { forwardRef, useId, type ChangeEvent, type InputHTMLAttributes } from "react";
import { AlertCircle } from "lucide-react";
import { TextInput } from "@astryxdesign/core/TextInput";
import { cn } from "@/lib/utils";

/** DESIGN_SPEC 3.2 shared field styling (input, select, textarea). */
export const fieldClasses = cn(
  "w-full h-11.5 rounded-md border border-border-strong bg-surface px-3 text-base text-ink placeholder:text-faint",
  "transition-[border-color,box-shadow] duration-(--duration-fast)",
  "hover:border-faint focus:border-primary focus:outline-none focus:ring-3 focus:ring-primary/15",
  "disabled:cursor-not-allowed disabled:bg-subtle disabled:text-muted disabled:hover:border-border-strong",
  "aria-[invalid=true]:border-danger aria-[invalid=true]:focus:ring-danger/15",
);

export function FieldLabel({ htmlFor, children, optional, className }: { htmlFor?: string; children: React.ReactNode; optional?: boolean; className?: string }) {
  return (
    <label htmlFor={htmlFor} className={cn("mb-1.5 block text-sm font-medium text-muted", className)}>
      {children}
      {optional && <span className="ml-1 font-normal text-muted">· Optional</span>}
    </label>
  );
}

export function FieldHint({ id, children }: { id?: string; children: React.ReactNode }) {
  return <p id={id} className="mt-1.5 text-xs text-muted">{children}</p>;
}

export function FieldError({ id, children }: { id?: string; children: React.ReactNode }) {
  return (
    <p id={id} role="alert" className="mt-1.5 flex items-start gap-1 text-xs text-danger">
      <AlertCircle className="mt-px size-3.5 shrink-0" strokeWidth={1.75} aria-hidden />
      <span>{children}</span>
    </p>
  );
}

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  hint?: string;
  /** Renders "(optional)" after the label. */
  optional?: boolean;
  /** Leading addon text such as "PKR". */
  prefix?: string;
  /** Trailing addon text such as "%" or "years". */
  suffix?: string;
  /** Leading 16px icon inside the field (e.g. search). */
  leadingIcon?: React.ReactNode;
  /** Right-align with tabular numerals (numeric inputs). */
  numeric?: boolean;
  wrapperClassName?: string;
}

const addon = "flex items-center border border-border-strong bg-subtle px-3 text-sm text-muted";

/**
 * Text typed into a server-rendered field before React hydrates stays on screen but never reaches state,
 * so the form would submit it as empty. The first time the element is attached, hand that text to onChange.
 */
const adopted = new WeakSet<HTMLInputElement>();
function adoptTypedValue(el: HTMLInputElement, { value, onChange }: InputHTMLAttributes<HTMLInputElement>) {
  if (adopted.has(el)) return;
  adopted.add(el);
  if (el.value && el.value !== String(value)) onChange?.({ target: el, currentTarget: el } as ChangeEvent<HTMLInputElement>);
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ className, wrapperClassName, label, error, hint, optional, prefix, suffix, leadingIcon, numeric, id, ...props }, ref) => {
    const auto = useId();
    const inputId = id ?? auto;
    const describedBy = [props["aria-describedby"], error ? `${inputId}-err` : hint ? `${inputId}-hint` : undefined]
      .filter(Boolean)
      .join(" ") || undefined;
    // Only controlled fields need this, and those are always inside client components (a function ref requires one).
    const controlled = props.value !== undefined && props.onChange !== undefined;
    const attach = (el: HTMLInputElement | null) => {
      if (typeof ref === "function") ref(el);
      else if (ref) ref.current = el;
      if (el) adoptTypedValue(el, props);
    };
    // Astryx TextInput covers controlled text fields. Uncontrolled (sign-in), number, date, file and
    // add-on fields stay native because TextInput cannot hold them.
    const type = (props.type ?? "text") as string;
    if (
      controlled && label && !prefix && !suffix && !leadingIcon && !numeric && ref === null &&
      ["text", "email", "password", "search", "tel", "url"].includes(type) &&
      props.maxLength === undefined && props["aria-describedby"] === undefined
    ) {
      return (
        <TextInput
          ref={attach}
          type={type as "text"}
          label={label}
          value={String(props.value ?? "")}
          onChange={(_, e) => props.onChange?.(e)}
          htmlName={props.name}
          autoComplete={props.autoComplete}
          inputMode={props.inputMode}
          placeholder={props.placeholder}
          description={hint}
          isOptional={optional}
          isDisabled={props.disabled}
          status={error ? { type: "error", message: error } : undefined}
          width="100%"
          containerClassName={wrapperClassName}
          controlClassName={cn("h-10", className)}
        />
      );
    }
    const field = (
      <input
        ref={controlled ? attach : ref}
        id={inputId}
        inputMode={numeric ? "decimal" : undefined}
        {...props}
        aria-invalid={!!error || props["aria-invalid"] || undefined}
        aria-describedby={describedBy}
        className={cn(
          fieldClasses,
          numeric && "tabular text-right",
          leadingIcon && "pl-9",
          prefix && "rounded-l-none",
          suffix && "rounded-r-none",
          className,
        )}
      />
    );
    return (
      <div className={cn("w-full", wrapperClassName)}>
        {label && (
          <FieldLabel htmlFor={inputId} optional={optional}>
            {label}
          </FieldLabel>
        )}
        {prefix || suffix || leadingIcon ? (
          <div className="relative flex">
            {prefix && <span className={cn(addon, "rounded-l-md border-r-0")}>{prefix}</span>}
            {leadingIcon && (
              <span className="pointer-events-none absolute inset-y-0 left-3 flex items-center text-muted [&_svg]:size-4" aria-hidden>
                {leadingIcon}
              </span>
            )}
            {field}
            {suffix && <span className={cn(addon, "rounded-r-md border-l-0")}>{suffix}</span>}
          </div>
        ) : (
          field
        )}
        {hint && !error && <FieldHint id={`${inputId}-hint`}>{hint}</FieldHint>}
        {error && <FieldError id={`${inputId}-err`}>{error}</FieldError>}
      </div>
    );
  },
);
Input.displayName = "Input";
