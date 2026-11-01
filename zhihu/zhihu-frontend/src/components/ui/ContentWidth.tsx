"use client";

import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

/** 带左侧二级菜单的模块使用整宽（与顶栏对齐），其余页面保持 1080 居中阅读宽度。 */
const WIDE = ["/admin", "/growth", "/decision", "/offer", "/rights", "/contract"];

export function ContentWidth({ children }: { children: ReactNode }) {
  const path = (usePathname() || "").replace(/^\/career/, "");
  const wide = WIDE.some((prefix) => path === prefix || path.startsWith(`${prefix}/`));
  return <div className={wide ? "w-full" : "w-full"}>{children}</div>;
}
