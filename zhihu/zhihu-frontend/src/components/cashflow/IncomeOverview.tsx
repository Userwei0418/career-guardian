import Link from "next/link";
import type { ReactNode } from "react";
import { TextLink } from "@/components/ui";

/** 收支首页：四项指标、工资条核对表、最近已确认流水表（F2 规范） */

type Money = string | number | null | undefined;

export function cny(value: Money, signed = false) {
  if (value === null || value === undefined || value === "") return "—";
  const n = Number(value);
  if (Number.isNaN(n)) return "—";
  const abs = Math.abs(n).toLocaleString("zh-CN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  if (!signed) return `${n < 0 ? "−" : ""}${abs}`;
  return `${n > 0 ? "+" : n < 0 ? "−" : ""}${abs}`;
}

function SectionHead({ title, extra, action, id }: { title: ReactNode; extra?: ReactNode; action?: ReactNode; id?: string }) {
  return (
    <div className="flex items-center justify-between gap-3 pb-2.5">
      <h2 id={id} className="text-base font-medium text-[var(--color-text)]">
        {title}
        {extra && <span className="ml-2 text-sm font-normal text-[var(--color-text-muted)]">{extra}</span>}
      </h2>
      {action}
    </div>
  );
}

function Stat({ label, value, note, tone }: { label: string; value: ReactNode; note?: ReactNode; tone?: "positive" | "danger" }) {
  const color = tone === "positive" ? "text-[var(--color-positive)]" : tone === "danger" ? "text-[var(--color-danger)]" : "text-[var(--color-text)]";
  return (
    <div className="flex min-w-0 flex-col gap-1 px-3 py-3 sm:px-5 sm:py-4">
      <p className="truncate text-xs text-[var(--color-text-muted)]">{label}</p>
      <p className={`truncate font-num text-base font-medium leading-6 sm:text-2xl sm:leading-8 ${color}`}>{value}</p>
      {note && <p className="truncate text-xs text-[var(--color-text-muted)]">{note}</p>}
    </div>
  );
}

export interface IncomeStatsData {
  income: string;
  expense: string;
  net: string;
  confirmedCount: number;
  incomeCount: number;
  expenseCount: number;
  pendingCount: number;
  previousNet?: string | null;
}

export function IncomeStats({ data }: { data: IncomeStatsData }) {
  const net = Number(data.net);
  const diff = data.previousNet != null ? net - Number(data.previousNet) : null;
  return (
    <section aria-label="本月收支指标" className="grid grid-cols-3 divide-x divide-[var(--color-border)] overflow-hidden rounded-[10px] border border-[var(--color-border)] bg-white lg:grid-cols-4">
      <Stat label="已确认收入" value={`¥${cny(data.income)}`} note={`${data.incomeCount} 笔`} />
      <Stat label="已确认支出" value={`¥${cny(data.expense)}`} note={`${data.expenseCount} 笔`} />
      <Stat label="结余" value={`¥${cny(data.net)}`} tone={net < 0 ? "danger" : "positive"} note={diff == null ? "收入减支出" : `较上月${diff >= 0 ? "多" : "少"} ¥${cny(Math.abs(diff))}`} />
      <div className="hidden lg:block"><Stat label="待确认流水" value={`${data.pendingCount} 笔`} note={data.pendingCount ? "确认后计入结余" : "没有待确认的流水"} /></div>
    </section>
  );
}

export interface PayslipLike {
  id: number;
  pay_month: string | null;
  employer_name: string | null;
  gross_salary: number | null;
  base_salary: number | null;
  performance: number | null;
  bonus: number | null;
  overtime_pay: number | null;
  allowance: number | null;
  social_insurance: number | null;
  housing_fund: number | null;
  individual_tax: number | null;
  attendance_deductions: number | null;
  meal_deductions: number | null;
  other_deductions: number | null;
  net_salary: number | null;
}

export interface PayslipCheckLike {
  key: string;
  status: "confirmed" | "attention" | "unverified";
  title: string;
  explanation: string;
  evidence: string[];
}

const payslipRows: { key: keyof PayslipLike; label: string; check?: string; deduct?: boolean }[] = [
  { key: "gross_salary", label: "应发工资", check: "arithmetic" },
  { key: "base_salary", label: "基本工资" },
  { key: "performance", label: "绩效" },
  { key: "bonus", label: "奖金" },
  { key: "overtime_pay", label: "加班费" },
  { key: "allowance", label: "补贴" },
  { key: "social_insurance", label: "社会保险（个人）", check: "insurance_housing", deduct: true },
  { key: "housing_fund", label: "住房公积金（个人）", check: "insurance_housing", deduct: true },
  { key: "individual_tax", label: "个人所得税", check: "individual_tax", deduct: true },
  { key: "attendance_deductions", label: "考勤扣款", deduct: true },
  { key: "meal_deductions", label: "餐费扣款", deduct: true },
  { key: "other_deductions", label: "其他扣款", deduct: true },
];

const checkStatus = {
  confirmed: { label: "已核清", cls: "text-[var(--color-positive)]" },
  attention: { label: "有差异", cls: "text-[var(--color-danger)]" },
  unverified: { label: "待核对", cls: "text-[var(--color-text-muted)]" },
};

const th = "px-4 py-2.5 text-xs font-normal text-[var(--color-text-muted)]";
const tdNum = "w-[120px] px-4 py-2.5 text-right font-num tabular-nums sm:w-[140px]";

export function PayslipCheckSection({ payslip, checks, attentionCount, unverifiedCount, loading, error }: { payslip: PayslipLike | null; checks: PayslipCheckLike[]; attentionCount: number; unverifiedCount: number; loading: boolean; error: string }) {
  if (!payslip) {
    return (
      <section aria-labelledby="payslip-check-title">
        <SectionHead id="payslip-check-title" title="工资条核对" action={<TextLink href="/payslip">录入工资条</TextLink>} />
        <div className="flex items-center justify-between gap-3 rounded-[10px] border border-dashed border-[var(--color-border-strong)] px-4 py-4 text-sm text-[var(--color-text-secondary)]">
          <span>还没有工资条。录入后会逐项核对社保、公积金和个税。</span>
          <Link href="/payslip" className="shrink-0 text-[13px] font-medium text-[var(--color-primary)]">去录入 →</Link>
        </div>
      </section>
    );
  }
  const monthLabel = payslip.pay_month ? `${Number(payslip.pay_month.slice(5, 7))}月` : "最近一份";
  const byKey = new Map(checks.map((c) => [c.key, c]));
  const rows = payslipRows.filter((r) => payslip[r.key] !== null && payslip[r.key] !== undefined && !(r.key !== "gross_salary" && Number(payslip[r.key]) === 0));
  const firstIssue = checks.find((c) => c.status === "attention") || checks.find((c) => c.status === "unverified");
  const statusText = attentionCount > 0 ? `有 ${attentionCount} 处差异` : unverifiedCount > 0 ? `${unverifiedCount} 项待核对` : checks.length ? "已核清" : "";
  return (
    <section aria-labelledby="payslip-check-title">
      <SectionHead id="payslip-check-title" title={`${monthLabel}工资条核对`} extra={payslip.employer_name || statusText} action={<TextLink href={`/payslip?payslip=${payslip.id}`}>重新核对</TextLink>} />
      {error && <p className="mb-3 rounded-[8px] border-l-[3px] border-[var(--color-danger)] bg-[var(--color-danger-light)] px-3.5 py-2.5 text-sm text-[var(--color-danger)]">工资条核对结果读取失败：{error}</p>}
      {!error && firstIssue && (
        <p className="mb-3 rounded-[8px] border-l-[3px] border-[var(--color-primary)] bg-[var(--color-primary-soft)] px-3.5 py-2.5 text-sm text-[var(--color-text)]">
          {attentionCount > 0 ? `发现 ${attentionCount} 处差异：` : `${unverifiedCount} 项还不能下结论：`}{firstIssue.title}。{firstIssue.explanation}
        </p>
      )}
      <div className="overflow-x-auto rounded-[10px] border border-[var(--color-border)] bg-white">
        <table className="w-full min-w-[560px] text-sm">
          <thead><tr className="border-b border-[var(--color-border-light)] bg-[var(--color-bg-subtle)]"><th className={`${th} text-left`}>项目</th><th className={`${th} text-right`}>工资条</th><th className={`${th} text-right`}>核对</th><th className={`${th} hidden text-left md:table-cell`}>依据</th></tr></thead>
          <tbody>
            {loading && <tr><td colSpan={4} className="px-4 py-3 text-[var(--color-text-muted)]">正在读取核对结果…</td></tr>}
            {rows.map((r) => {
              const c = r.check ? byKey.get(r.check) : undefined;
              const st = c ? checkStatus[c.status] : null;
              return (
                <tr key={r.key} className={`border-b border-[var(--color-border-light)] ${c?.status === "attention" ? "bg-[var(--color-primary-soft)]" : ""}`}>
                  <td className="px-4 py-2.5 text-[var(--color-text)]">{r.label}</td>
                  <td className={tdNum}>{r.deduct ? "−" : ""}{cny(payslip[r.key] as number)}</td>
                  <td className={`w-[96px] px-4 py-2.5 text-right text-[13px] ${st?.cls || "text-[var(--color-text-muted)]"}`}>{st?.label || "—"}</td>
                  <td className="hidden max-w-[360px] truncate px-4 py-2.5 text-xs text-[var(--color-text-muted)] md:table-cell" title={c?.evidence.join("；")}>{c?.evidence[0] || ""}</td>
                </tr>
              );
            })}
            <tr className="bg-[var(--color-bg-subtle)]">
              <td className="px-4 py-2.5 font-medium">实发</td>
              <td className={`${tdNum} font-medium`}>{cny(payslip.net_salary)}</td>
              <td className={`w-[96px] px-4 py-2.5 text-right text-[13px] ${byKey.get("arrival_amount") ? checkStatus[byKey.get("arrival_amount")!.status].cls : "text-[var(--color-text-muted)]"}`}>{byKey.get("arrival_amount") ? checkStatus[byKey.get("arrival_amount")!.status].label : "—"}</td>
              <td className="hidden px-4 py-2.5 text-xs text-[var(--color-text-muted)] md:table-cell">{byKey.get("arrival_amount")?.title || ""}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  );
}

export interface TransactionLike {
  id: number;
  direction: "income" | "expense" | "transfer";
  amount: string;
  transaction_date: string;
  category_name: string | null;
  merchant: string | null;
  description: string | null;
}

export function RecentLedgerTable({ transactions, total, loading, month, onOpen }: { transactions: TransactionLike[]; total?: number; loading: boolean; month: string; onOpen: (item: TransactionLike) => void }) {
  const rows = transactions.slice(0, 8);
  return (
    <section aria-labelledby="recent-ledger-title">
      <SectionHead id="recent-ledger-title" title="最近已确认流水" extra={`${total ?? transactions.length} 笔`} action={<TextLink href={`/income/ledger?month=${month}`}>全部流水</TextLink>} />
      {loading ? <div className="h-40 animate-pulse rounded-[10px] bg-[var(--color-bg-subtle)]" /> : rows.length === 0 ? (
        <div className="rounded-[10px] border border-dashed border-[var(--color-border-strong)] px-4 py-4 text-sm text-[var(--color-text-secondary)]">本月还没有已确认流水。导入账单或手工记录后会出现在这里。</div>
      ) : (
        <div className="overflow-x-auto rounded-[10px] border border-[var(--color-border)] bg-white">
          <table className="w-full min-w-[520px] text-sm">
            <thead><tr className="border-b border-[var(--color-border-light)] bg-[var(--color-bg-subtle)]"><th className={`${th} text-left`}>说明</th><th className={`${th} text-right`}>日期</th><th className={`${th} text-right`}>分类</th><th className={`${th} text-right`}>金额</th></tr></thead>
            <tbody>
              {rows.map((t) => {
                const sign = t.direction === "income" ? 1 : t.direction === "expense" ? -1 : 0;
                const label = [t.merchant, t.description].filter(Boolean).join(" · ") || t.category_name || "未命名流水";
                return (
                  <tr key={t.id} onClick={() => onOpen(t)} className="cursor-pointer border-b border-[var(--color-border-light)] last:border-b-0 hover:bg-[var(--color-bg-subtle)]">
                    <td className="max-w-[420px] truncate px-4 py-2.5 text-[var(--color-text)]">{label}</td>
                    <td className="w-[100px] px-4 py-2.5 text-right font-num text-[var(--color-text-muted)]">{t.transaction_date.slice(5)}</td>
                    <td className="w-[100px] px-4 py-2.5 text-right text-[var(--color-text-secondary)]">{t.direction === "transfer" ? "转账" : t.category_name || "未分类"}</td>
                    <td className={`${tdNum} ${sign > 0 ? "text-[var(--color-positive)]" : "text-[var(--color-text)]"}`}>{sign === 0 ? "" : sign > 0 ? "+" : "−"}{cny(t.amount)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
