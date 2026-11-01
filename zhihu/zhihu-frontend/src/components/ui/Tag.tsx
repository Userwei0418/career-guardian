import type { ReactNode } from "react";

export type TagTone = "neutral" | "primary" | "warning" | "success" | "danger";
const tones: Record<TagTone, string> = {
  neutral: "bg-[var(--color-bg-warm)] text-[var(--color-text-secondary)]",
  primary: "bg-[var(--color-primary-soft)] text-[var(--color-primary)]",
  warning: "bg-[var(--color-primary-selected)] text-[var(--color-primary-dark)]",
  success: "bg-[var(--color-success-light)] text-[var(--color-success)]",
  danger: "bg-[var(--color-danger-light)] text-[var(--color-danger)]",
};

export function Tag({ tone = "neutral", children, className = "" }: { tone?: TagTone; children: ReactNode; className?: string }) {
  return <span className={`inline-flex items-center rounded-[6px] px-2 text-xs font-medium leading-5 ${tones[tone]} ${className}`}>{children}</span>;
}

/** 状态：进行中 / 已完成 / 待处理 / 未开始 / 有风险 */
export function Status({ status }: { status: "active" | "done" | "pending" | "idle" | "risk" }) {
  const map = { active: ["primary", "进行中"], done: ["success", "已完成"], pending: ["warning", "待处理"], idle: ["neutral", "未开始"], risk: ["danger", "有风险"] } as const;
  const [tone, label] = map[status];
  return <Tag tone={tone}>{label}</Tag>;
}
