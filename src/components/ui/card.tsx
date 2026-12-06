import { cn } from "@/lib/utils";

interface Props {
  children: React.ReactNode;
  className?: string;
}

export function Card({ children, className }: Props) {
  return <section className={cn("rounded-lg border border-border bg-surface", className)}>{children}</section>;
}
export function CardHeader({ children, className, title, description, actions }: Partial<Props> & {
  title?: string;
  description?: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className={cn("flex flex-wrap items-start justify-between gap-3 border-b border-border px-5 py-4", className)}>
      {title ? (
        <div>
          <h2 className="text-base font-semibold text-ink">{title}</h2>
          {description && <p className="mt-0.5 text-sm text-muted">{description}</p>}
        </div>
      ) : null}
      {children}
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </div>
  );
}
export function CardContent({ children, className }: Props) {
  return <div className={cn("p-5", className)}>{children}</div>;
}
export function CardFooter({ children, className }: Props) {
  return <div className={cn("border-t border-border px-5 py-4", className)}>{children}</div>;
}
