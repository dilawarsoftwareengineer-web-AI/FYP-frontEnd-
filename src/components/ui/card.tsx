import { Card as AstryxCard } from "@astryxdesign/core/Card";
import { cn } from "@/lib/utils";

interface Props {
  children?: React.ReactNode;
  className?: string;
}

/** Astryx Card with no padding of its own; a labelled card stays a named region. `Card` and `Panel` are the same. */
export function Card({ children, className, as: Tag = "section", ...rest }: Props & { as?: "section" | "div" | "article"; id?: string; "aria-labelledby"?: string }) {
  const role = Tag === "article" ? "article" : rest["aria-labelledby"] ? "region" : undefined;
  return (
    <AstryxCard padding={0} role={role} className={cn("min-w-0", className)} {...rest}>
      {children}
    </AstryxCard>
  );
}
export const Panel = Card;

export function CardHeader({
  children,
  className,
  title,
  description,
  actions,
  titleId,
}: Props & {
  title?: React.ReactNode;
  description?: React.ReactNode;
  actions?: React.ReactNode;
  titleId?: string;
}) {
  return (
    <div className={cn("flex flex-wrap items-start justify-between gap-x-4 gap-y-2 border-b border-border px-4 py-4 sm:px-5", className)}>
      {title ? (
        <div className="min-w-0">
          <h2 id={titleId} className="text-md font-bold text-ink">{title}</h2>
          {description && <p className="mt-0.5 text-sm text-muted">{description}</p>}
        </div>
      ) : null}
      {children}
      {actions && <div className="flex shrink-0 items-center gap-1">{actions}</div>}
    </div>
  );
}
export const PanelHeader = CardHeader;

export function CardContent({ children, className }: Props) {
  return <div className={cn("p-4 sm:p-5", className)}>{children}</div>;
}
export const PanelBody = CardContent;

export function CardFooter({ children, className }: Props) {
  return <div className={cn("rounded-b-lg border-t border-border bg-subtle px-4 py-3 sm:px-5", className)}>{children}</div>;
}
export const PanelFooter = CardFooter;
