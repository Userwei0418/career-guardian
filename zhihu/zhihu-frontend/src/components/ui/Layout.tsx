import type { ReactNode } from "react";

export function Container({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`mx-auto w-full max-w-[1080px] px-4 sm:px-6 ${className}`}>{children}</div>;
}

export function PageHeader({ meta, title, description, actions }: { meta?: ReactNode; title: ReactNode; description?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0">
        {meta && <p className="mb-2 text-xs text-[var(--color-text-muted)]">{meta}</p>}
        <h1 className="text-2xl font-bold leading-[34px] text-[var(--color-text)]">{title}</h1>
        {description && <p className="mt-2 text-sm text-[var(--color-text-secondary)]">{description}</p>}
      </div>
      {actions && <div className="flex shrink-0 flex-wrap gap-2">{actions}</div>}
    </header>
  );
}

export function SectionHeader({ title, count, extra, action }: { title: ReactNode; count?: ReactNode; extra?: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-3 pb-2.5">
      <h2 className="text-base font-medium text-[var(--color-text)]">
        {title}
        {count !== undefined && <span className="ml-2 text-sm font-normal text-[var(--color-text-muted)]">{count}</span>}
        {extra && <span className="ml-2 text-sm font-normal text-[var(--color-text-muted)]">{extra}</span>}
      </h2>
      {action}
    </div>
  );
}

export function Panel({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`overflow-hidden rounded-[10px] border border-[var(--color-border)] bg-white ${className}`}>{children}</div>;
}

export function ListItem({ title, description, leading, trailing, className = "" }: { title: ReactNode; description?: ReactNode; leading?: ReactNode; trailing?: ReactNode; className?: string }) {
  return (
    <div className={`flex flex-wrap items-center gap-x-3 gap-y-2 sm:flex-nowrap border-b border-[var(--color-border-light)] px-4 py-3.5 last:border-b-0 ${className}`}>
      {leading}
      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium text-[var(--color-text)]">{title}</p>
        {description && <p className="mt-0.5 text-xs text-[var(--color-text-muted)]">{description}</p>}
      </div>
      {trailing && <div className="w-full sm:w-auto sm:shrink-0">{trailing}</div>}
    </div>
  );
}

export function EmptyState({ text, action }: { text: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-start gap-3 rounded-[10px] border border-dashed border-[var(--color-border-strong)] px-4 py-5 text-sm text-[var(--color-text-secondary)] sm:flex-row sm:items-center sm:justify-between">
      <span>{text}</span>
      {action}
    </div>
  );
}
