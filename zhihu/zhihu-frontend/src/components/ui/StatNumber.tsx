import type { ReactNode } from "react";

const sizes = { lg: "text-[32px]", md: "text-2xl", sm: "text-lg", xs: "text-sm" };

export function formatAmount(value: number | null | undefined, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return value.toLocaleString("zh-CN", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

export function StatNumber({ label, value, note, tone = "default", size = "md" }: { label: ReactNode; value: ReactNode; note?: ReactNode; tone?: "default" | "positive" | "danger" | "primary"; size?: keyof typeof sizes }) {
  const color = { default: "text-[var(--color-text)]", positive: "text-[var(--color-positive)]", danger: "text-[var(--color-danger)]", primary: "text-[var(--color-primary)]" }[tone];
  return (
    <div className="min-w-0 px-4 py-4">
      <p className="text-xs text-[var(--color-text-muted)]">{label}</p>
      <p className={`mt-1 font-num leading-tight ${sizes[size]} ${color}`}>{value}</p>
      {note && <p className="mt-1 text-xs text-[var(--color-text-muted)]">{note}</p>}
    </div>
  );
}

export function StatGrid({ children, cols = 3 }: { children: ReactNode; cols?: 2 | 3 | 4 }) {
  const c = { 2: "sm:grid-cols-2", 3: "sm:grid-cols-3", 4: "sm:grid-cols-2 lg:grid-cols-4" }[cols];
  return <div className={`grid grid-cols-1 divide-y divide-[var(--color-border-light)] rounded-[10px] border border-[var(--color-border)] bg-white sm:divide-x sm:divide-y-0 ${c}`}>{children}</div>;
}
