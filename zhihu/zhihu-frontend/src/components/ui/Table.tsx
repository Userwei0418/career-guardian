import type { ReactNode } from "react";

export type Column<T> = { key: string; header: ReactNode; align?: "left" | "right"; render: (row: T) => ReactNode; numeric?: boolean };

export function Table<T>({ columns, rows, rowKey, rowClassName }: { columns: Column<T>[]; rows: T[]; rowKey: (row: T, i: number) => string; rowClassName?: (row: T) => string }) {
  return (
    <div className="overflow-x-auto rounded-[10px] border border-[var(--color-border)] bg-white">
      <table className="w-full min-w-[520px] text-sm">
        <thead>
          <tr className="bg-[var(--color-bg-subtle)] text-xs text-[var(--color-text-muted)]">
            {columns.map((c) => <th key={c.key} className={`border-b border-[var(--color-border)] px-4 py-2.5 font-normal ${c.align === "right" ? "text-right" : "text-left"}`}>{c.header}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={rowKey(row, i)} className={`border-b border-[var(--color-border-light)] last:border-b-0 ${rowClassName?.(row) || ""}`}>
              {columns.map((c) => <td key={c.key} className={`px-4 py-2.5 ${c.align === "right" ? "text-right" : "text-left"} ${c.numeric ? "font-num tabular-nums" : ""}`}>{c.render(row)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
