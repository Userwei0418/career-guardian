"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { activeSection } from "./navItems";

const tabs = [
  { href: "/today", label: "今日" },
  { href: "/opportunity", label: "机会" },
  { href: "/decision", label: "决策" },
  { href: "/income", label: "收支" },
];
const more = [
  { href: "/rights", label: "权益" },
  { href: "/growth", label: "成长" },
  { href: "/knowledge", label: "知识库" },
  { href: "/profile", label: "个人中心" },
];

export default function MobileTabBar() {
  const pathname = usePathname();
  const current = activeSection(pathname);
  const [open, setOpen] = useState(false);
  const moreActive = current === "/rights" || current === "/growth" || pathname?.startsWith("/knowledge") || pathname?.startsWith("/profile");

  return (
    <>
      {open && (
        <div className="fixed inset-0 z-40 bg-[rgba(28,26,23,0.2)] md:hidden" onClick={() => setOpen(false)}>
          <div className="absolute inset-x-0 bottom-14 border-t border-[var(--color-border)] bg-white py-2" onClick={(e) => e.stopPropagation()} role="menu">
            {more.map((item) => (
              <Link key={item.href} href={item.href} onClick={() => setOpen(false)} role="menuitem"
                className={`block px-5 py-3 text-sm ${pathname === item.href || pathname?.startsWith(`${item.href}/`) || current === item.href ? "font-medium text-[var(--color-primary)]" : "text-[var(--color-text)]"}`}>{item.label}</Link>
            ))}
          </div>
        </div>
      )}
      <nav className="fixed inset-x-0 bottom-0 z-50 grid h-14 grid-cols-5 border-t border-[var(--color-border)] bg-white pb-[env(safe-area-inset-bottom)] md:hidden" aria-label="移动端主导航">
        {tabs.map((t) => {
          const active = current === t.href;
          return <Link key={t.href} href={t.href} aria-current={active ? "page" : undefined} className={`flex flex-col items-center justify-center text-[12px] ${active ? "font-medium text-[var(--color-primary)]" : "text-[var(--color-text-secondary)]"}`}>
            <span className={`mb-1 h-0.5 w-5 ${active ? "bg-[var(--color-primary)]" : "bg-transparent"}`} />{t.label}</Link>;
        })}
        <button type="button" onClick={() => setOpen((v) => !v)} aria-expanded={open} className={`flex flex-col items-center justify-center text-[12px] ${moreActive || open ? "font-medium text-[var(--color-primary)]" : "text-[var(--color-text-secondary)]"}`}>
          <span className={`mb-1 h-0.5 w-5 ${moreActive ? "bg-[var(--color-primary)]" : "bg-transparent"}`} />更多</button>
      </nav>
    </>
  );
}
