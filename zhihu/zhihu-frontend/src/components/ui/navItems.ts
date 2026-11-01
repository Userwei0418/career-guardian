export const mainNav = [
  { href: "/today", label: "今日" },
  { href: "/opportunity", label: "机会" },
  { href: "/decision", label: "决策" },
  { href: "/rights", label: "权益" },
  { href: "/income", label: "收支" },
  { href: "/growth", label: "成长" },
];

export const growthNav = [
  { href: "/growth", label: "总览" },
  { href: "/growth/work", label: "当下的事" },
  { href: "/growth/assets", label: "过去的果" },
  { href: "/growth/direction", label: "未来的路" },
];

/** 子路由归属到哪个主模块 */
const sectionMap: Record<string, string> = {
  "/offer": "/decision",
  "/contract": "/rights",
  "/checklist": "/rights",
  "/payslip": "/income",
  "/salary": "/income",
  "/finance": "/income",
  "/dashboard": "/today",
  "/events": "/today",
  "/persona": "/today",
};

export function activeSection(pathname: string | null) {
  if (!pathname) return "";
  for (const item of mainNav) if (pathname === item.href || pathname.startsWith(`${item.href}/`)) return item.href;
  for (const [prefix, target] of Object.entries(sectionMap)) if (pathname === prefix || pathname.startsWith(`${prefix}/`)) return target;
  return "";
}
