import { forwardRef, useId, type TextareaHTMLAttributes } from "react";
import { TextArea } from "@astryxdesign/core/TextArea";
import { cn } from "@/lib/utils";
import { FieldError, FieldHint, FieldLabel, fieldClasses } from "./input";

export interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  error?: string;
  hint?: string;
  optional?: boolean;
  wrapperClassName?: string;
}

/** DESIGN_SPEC 3.2 textarea. */
export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ className, wrapperClassName, label, error, hint, optional, id, ...props }, ref) => {
    const auto = useId();
    const tid = id ?? auto;
    if (label && props.value !== undefined && props.onChange) {
      return (
        <TextArea
          ref={ref}
          label={label}
          value={String(props.value)}
          onChange={(_, e) => props.onChange?.(e)}
          htmlName={props.name}
          htmlMaxLength={props.maxLength}
          rows={props.rows}
          placeholder={props.placeholder}
          description={hint}
          isOptional={optional}
          isDisabled={props.disabled}
          status={error ? { type: "error", message: error } : undefined}
          width="100%"
          containerClassName={wrapperClassName}
          controlClassName={className}
        />
      );
    }
    return (
      <div className={cn("w-full", wrapperClassName)}>
        {label && <FieldLabel htmlFor={tid} optional={optional}>{label}</FieldLabel>}
        <textarea
          ref={ref}
          id={tid}
          aria-invalid={!!error || undefined}
          aria-describedby={error ? `${tid}-err` : hint ? `${tid}-hint` : undefined}
          className={cn(fieldClasses, "h-auto min-h-24 py-2 leading-(--text-base--line-height)", className)}
          {...props}
        />
        {hint && !error && <FieldHint id={`${tid}-hint`}>{hint}</FieldHint>}
        {error && <FieldError id={`${tid}-err`}>{error}</FieldError>}
      </div>
    );
  },
);
Textarea.displayName = "Textarea";
