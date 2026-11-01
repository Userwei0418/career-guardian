"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import type { ReactNode } from "react";

export type SubNavItem = { key: string; label: string; href?: string; count?: number };

/** 二级导航：桌面端为内容区左侧竖向菜单，移动端折叠为下拉选择。 */
export function SubNav({ items, active, onSelect, label, children }: { items: SubNavItem[]; active: string; onSelect?: (key: string) => void; label: string; children: ReactNode }) {
  const router = useRouter();
  const unique = items.filter((item, index) => items.findIndex((other) => other.key === item.key) === index);
  const choose = (key: string) => {
    const item = unique.find((entry) => entry.key === key);
    if (item?.href) router.push(item.href); else onSelect?.(key);
  };
  const cls = (on: boolean) => `-ml-px flex items-center justify-between border-l-2 px-3 py-2 text-sm transition-colors ${on ? "border-[var(--color-primary)] bg-[var(--color-primary-soft)] font-medium text-[var(--color-primary)]" : "border-transparent text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-warm)] hover:text-[var(--color-text)]"}`;
  return (
    <div className="md:grid md:grid-cols-[188px_minmax(0,1fr)] md:gap-8">
      <nav aria-label={label} className="mb-5 md:mb-0">
        <select aria-label={label} value={active} onChange={(event) => choose(event.target.value)} className="w-full rounded-[8px] border border-[var(--color-border)] bg-white px-3 py-2 text-sm md:hidden">
          {unique.map((item) => <option key={item.key} value={item.key}>{item.label}{item.count != null ? `（${item.count}）` : ""}</option>)}
        </select>
        <ul className="sticky top-20 hidden border-l border-[var(--color-border)] md:block">
          {unique.map((item) => {
            const on = item.key === active;
            const inner = <><span>{item.label}</span>{item.count != null && <span className="font-num text-xs text-[var(--color-text-muted)]">{item.count}</span>}</>;
            return <li key={item.key}>{item.href ? <Link href={item.href} aria-current={on ? "page" : undefined} className={cls(on)}>{inner}</Link> : <button type="button" onClick={() => choose(item.key)} aria-current={on ? "page" : undefined} className={`w-full text-left ${cls(on)}`}>{inner}</button>}</li>;
          })}
        </ul>
      </nav>
      <div className="min-w-0">{children}</div>
    </div>
  );
}

/** 页内视图切换：小号分段控件。 */
export function Segmented<K extends string>({ options, value, onChange, label }: { options: { key: K; label: string }[]; value: K; onChange: (key: K) => void; label: string }) {
  return (
    <div role="tablist" aria-label={label} className="inline-flex rounded-[8px] border border-[var(--color-border)] bg-[var(--color-bg-subtle)] p-0.5">
      {options.map((option) => <button key={option.key} type="button" role="tab" aria-selected={value === option.key} onClick={() => onChange(option.key)} className={`rounded-[6px] px-3 py-1 text-sm transition-colors ${value === option.key ? "bg-white font-medium text-[var(--color-primary)] shadow-[0_0_0_1px_var(--color-border)]" : "text-[var(--color-text-secondary)] hover:text-[var(--color-text)]"}`}>{option.label}</button>)}
    </div>
  );
}
