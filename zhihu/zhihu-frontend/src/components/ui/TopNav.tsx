"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { useAuth } from "@/stores/auth";
import { activeSection, growthNav, mainNav } from "./navItems";

export default function TopNav() {
  const pathname = usePathname();
  const { username, isAdmin, logout, restore } = useAuth();
  const [open, setOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  const current = activeSection(pathname);
  const isGrowth = pathname === "/growth" || Boolean(pathname?.startsWith("/growth/"));

  useEffect(() => { restore(); }, [restore]);
  useEffect(() => {
    const onDown = (e: MouseEvent) => { if (menuRef.current && !menuRef.current.contains(e.target as Node)) setOpen(false); };
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("mousedown", onDown); document.removeEventListener("keydown", onKey); };
  }, []);

  const initial = (username || "我").slice(0, 1);

  return (
    <header className="sticky top-0 z-50 border-b border-[var(--color-border)] bg-white">
      <div className="mx-auto flex h-12 max-w-[1080px] items-center gap-8 px-4 sm:px-6 md:h-14">
        <Link href="/today" className="shrink-0 font-[family-name:var(--font-serif)] text-lg font-semibold text-[var(--color-primary)]" aria-label="职护首页">职护</Link>

        <nav className="hidden h-full items-stretch gap-1 md:flex" aria-label="主导航">
          {mainNav.map((item) => {
            const active = current === item.href;
            return (
              <Link key={item.href} href={item.href} aria-current={active ? "page" : undefined}
                className={`flex items-center border-b-2 px-3 text-sm transition-colors ${active ? "border-[var(--color-primary)] font-medium text-[var(--color-primary)]" : "border-transparent text-[var(--color-text-secondary)] hover:text-[var(--color-text)]"}`}>
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="relative ml-auto flex items-center gap-4" ref={menuRef}>
          <Link href="/knowledge" className="hidden text-[13px] text-[var(--color-text-secondary)] hover:text-[var(--color-text)] md:block">知识库</Link>
          <button type="button" onClick={() => setOpen((v) => !v)} aria-expanded={open} aria-haspopup="menu" className="flex items-center gap-2">
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[var(--color-primary-selected)] text-xs text-[var(--color-primary-dark)]">{initial}</span>
            <span className="hidden max-w-28 truncate text-[13px] text-[var(--color-text)] sm:inline">{username || "我的"}</span>
          </button>
          {open && (
            <div className="absolute right-0 top-full mt-2 w-44 rounded-[8px] border border-[var(--color-border)] bg-white py-1 shadow-[var(--shadow-lg)]" role="menu">
              <Link href="/profile" onClick={() => setOpen(false)} className="block px-4 py-2 text-sm text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-warm)]" role="menuitem">个人中心</Link>
              <Link href="/knowledge" onClick={() => setOpen(false)} className="block px-4 py-2 text-sm text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-warm)] md:hidden" role="menuitem">知识库</Link>
              {isAdmin && <Link href="/admin" onClick={() => setOpen(false)} className="block px-4 py-2 text-sm text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-warm)]" role="menuitem">管理后台</Link>}
              <div className="my-1 border-t border-[var(--color-border-light)]" />
              <button type="button" onClick={() => { setOpen(false); logout(); }} className="w-full px-4 py-2 text-left text-sm text-[var(--color-text-muted)] hover:bg-[var(--color-bg-warm)] hover:text-[var(--color-danger)]" role="menuitem">退出登录</button>
            </div>
          )}
        </div>
      </div>

      {isGrowth && (
        <nav className="border-t border-[var(--color-border-light)] bg-[var(--color-bg-subtle)]" aria-label="成长子导航">
          <div className="mx-auto flex max-w-[1080px] gap-1 overflow-x-auto px-4 sm:px-6">
            {growthNav.map((item) => {
              const active = item.href === "/growth" ? pathname === "/growth" : pathname === item.href || Boolean(pathname?.startsWith(`${item.href}/`));
              return <Link key={item.href} href={item.href} aria-current={active ? "page" : undefined} className={`shrink-0 border-b-2 px-3 py-2 text-[13px] ${active ? "border-[var(--color-primary)] text-[var(--color-primary)]" : "border-transparent text-[var(--color-text-secondary)] hover:text-[var(--color-text)]"}`}>{item.label}</Link>;
            })}
          </div>
        </nav>
      )}
    </header>
  );
}
