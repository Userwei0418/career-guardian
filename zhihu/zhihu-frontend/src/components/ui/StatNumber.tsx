import type { ReactNode } from "react";

const sizes = { lg: "text-[32px]", md: "text-base sm:text-2xl", sm: "text-lg", xs: "text-sm" };

export function formatAmount(value: number | null | undefined, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return value.toLocaleString("zh-CN", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

export function StatNumber({ label, value, note, tone = "default", size = "md" }: { label: ReactNode; value: ReactNode; note?: ReactNode; tone?: "default" | "positive" | "danger" | "primary"; size?: keyof typeof sizes }) {
  const color = { default: "text-[var(--color-text)]", positive: "text-[var(--color-positive)]", danger: "text-[var(--color-danger)]", primary: "text-[var(--color-primary)]" }[tone];
  return (
    <div className="flex min-w-0 flex-col gap-1 px-3 py-3 sm:px-5 sm:py-4">
      <p className="text-xs text-[var(--color-text-muted)]">{label}</p>
      <p className={`truncate font-num font-medium leading-8 ${sizes[size]} ${color}`}>{value}</p>
      {note && <p className="truncate text-xs text-[var(--color-text-muted)]">{note}</p>}
    </div>
  );
}

export function StatGrid({ children, cols = 3 }: { children: ReactNode; cols?: 2 | 3 | 4 }) {
  const c = { 2: "grid-cols-2", 3: "grid-cols-3", 4: "grid-cols-2 lg:grid-cols-4" }[cols];
  return <div className={`grid divide-x divide-[var(--color-border)] overflow-hidden rounded-[10px] border border-[var(--color-border)] bg-white ${c}`}>{children}</div>;
}
