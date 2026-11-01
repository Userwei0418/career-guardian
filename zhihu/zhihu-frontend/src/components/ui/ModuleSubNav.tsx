"use client";

import { usePathname, useSearchParams } from "next/navigation";
import { Suspense, type ReactNode } from "react";
import { SubNav } from "@/components/ui/SubNav";

type Item = { key: string; label: string; carry?: string; alt?: string };
const MODULES: Record<string, { label: string; items: Item[] }> = {
  decision: {
    label: "决策导航",
    items: [
      { key: "/decision", label: "全部 Offer" },
      { key: "/offer/new", label: "录入 Offer" },
      { key: "/offer/confirm", label: "核对事实", carry: "offerId" },
      { key: "/offer/preferences", label: "现实底线", carry: "offerId" },
      { key: "/offer/report", label: "Offer 报告", carry: "offerId" },
      { key: "/offer/hr-questions", label: "HR 问题", carry: "offerId" },
      { key: "/offer/compare", label: "比较 Offer" },
    ],
  },
  income: {
    label: "收支导航",
    items: [
      { key: "/income", label: "收支总览" },
      { key: "/income/ledger", label: "流水账本" },
      { key: "/income/tools", label: "预算与订阅" },
      { key: "/payslip", label: "工资条核对" },
      { key: "/salary", label: "到手收入计算", carry: "offerId" },
    ],
  },
  rights: {
    label: "权益导航",
    items: [
      { key: "/rights", label: "我的合同" },
      { key: "/contract/new", label: "新建合同审查" },
      { key: "/contract/review", label: "审查结果", carry: "id", alt: "contractId" },
      { key: "/contract/consistency", label: "Offer 与合同对照", carry: "contractId", alt: "id" },
      { key: "/checklist", label: "签约前清单", carry: "contractId", alt: "id" },
    ],
  },
};

function Inner({ module, children }: { module: keyof typeof MODULES; children: ReactNode }) {
  const path = (usePathname() || "").replace(/^\/career/, "").replace(/\/$/, "");
  const params = useSearchParams();
  const config = MODULES[module];
  const items = config.items.map((item) => {
    const value = item.carry ? params.get(item.carry) || (item.alt ? params.get(item.alt) : null) : null;
    return { key: item.key, label: item.label, href: value ? `${item.key}?${item.carry}=${value}` : item.key };
  });
  // Longest matching key wins, so /income/ledger is not shadowed by /income.
  const active = config.items
    .filter((item) => path === item.key || path.startsWith(`${item.key}/`))
    .sort((a, b) => b.key.length - a.key.length)[0]?.key || config.items[0].key;
  return <SubNav label={config.label} items={items} active={active}>{children}</SubNav>;
}

export function ModuleSubNav({ module, children }: { module: keyof typeof MODULES; children: ReactNode }) {
  return <Suspense fallback={<div className="md:pl-[220px]">{children}</div>}><Inner module={module}>{children}</Inner></Suspense>;
}
