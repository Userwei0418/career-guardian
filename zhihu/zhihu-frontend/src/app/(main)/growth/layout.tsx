"use client";

import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { SubNav } from "@/components/ui/SubNav";

const items = [
  { key: "/growth", label: "成长概览", href: "/growth" },
  { key: "/growth/work", label: "工作现场", href: "/growth/work" },
  { key: "/growth/assets", label: "职业资产", href: "/growth/assets" },
  { key: "/growth/direction", label: "职业方向", href: "/growth/direction" },
];

export default function GrowthLayout({ children }: { children: ReactNode }) {
  const pathname = (usePathname() || "/growth").replace(/^\/career/, "").replace(/\/$/, "") || "/growth";
  const active = items.slice().reverse().find((item) => pathname === item.key || pathname.startsWith(`${item.key}/`))?.key || "/growth";
  return <SubNav label="成长导航" items={items} active={active}>{children}</SubNav>;
}
