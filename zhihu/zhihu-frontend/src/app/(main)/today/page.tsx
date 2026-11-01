"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Button, ButtonLink, EmptyState, ListItem, PageHeader, Panel, SectionHeader, StatGrid, StatNumber, Tag, TextLink, formatAmount } from "@/components/ui";
import type { TagTone } from "@/components/ui";
import CareerStageCompanion, {
  CareerKnowledgeArticle,
  careerStageFromProfile,
} from "@/components/today/CareerStageCompanion";
import { api } from "@/lib/api";
import { useAuth } from "@/stores/auth";
import {
  GuardianDomain,
  GuardianDomainState,
  GuardianStateResponse,
  guardianDomainMeta,
} from "@/types/guardian";
import { MarketOverviewResponse } from "@/types/market";

interface ProfileContext {
  career_stage: string | null;
  target_roles: string[] | null;
}

const domainActionLabel: Record<GuardianDomain, string> = {
  opportunity: "继续准备目标岗位",
  decision: "继续分析 Offer",
  rights: "继续检查签约条件",
  income: "继续核对收入",
  growth: "继续推进成长任务",
};

const statusTone: Record<string, TagTone> = { empty: "neutral", active: "primary", attention: "warning", complete: "success", unavailable: "neutral" };

interface MonthCashflow { income: string; expense: string; net: string; confirmed_count: number; pending_count: number }

function monthKey() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

const statusLabel = {
  empty: "未开始",
  active: "进行中",
  attention: "待处理",
  complete: "已完成",
  unavailable: "暂不可用",
};

function StateSkeleton() {
  return (
    <div className="flex gap-3 overflow-hidden" aria-label="正在读取职业状态">
      {Array.from({ length: 5 }).map((_, index) => <div key={index} className="h-12 flex-1 animate-pulse rounded-[8px] bg-[var(--color-bg-warm)]" />)}
    </div>
  );
}

function timeGreeting() {
  const hour = new Date().getHours();
  if (hour < 6) return "夜深了";
  if (hour < 12) return "早上好";
  if (hour < 14) return "中午好";
  if (hour < 18) return "下午好";
  return "晚上好";
}

function formatRecordTime(value: string | null) {
  if (!value) return "尚无相关职业事件";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "更新时间待确认";
  return `记录于 ${date.toLocaleDateString("zh-CN", { month: "numeric", day: "numeric" })}`;
}

function marketModeLabel(dataMode: MarketOverviewResponse["data_mode"]) {
  return {
    live: "实时数据",
    historical: "历史样本",
    fixture: "脱敏示例",
    unknown: "数据口径待确认",
  }[dataMode];
}

function marketWindowLabel(value: string | null) {
  if (!value) return "样本时间待确认";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "样本时间待确认";
  return `样本截至 ${date.toLocaleDateString("zh-CN", { year: "numeric", month: "numeric", day: "numeric" })}`;
}

function decisionSignal(domains: GuardianDomainState[]) {
  const candidates = ["decision", "rights", "income"] as const;
  const priority = { attention: 0, active: 1, complete: 2, empty: 3, unavailable: 4 };
  return candidates
    .map((domain) => domains.find((item) => item.domain === domain))
    .filter((item): item is GuardianDomainState => Boolean(item))
    .sort((left, right) => priority[left.status] - priority[right.status])[0];
}

export default function TodayPage() {
  const { username } = useAuth();
  const [guardianState, setGuardianState] = useState<GuardianStateResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [profile, setProfile] = useState<ProfileContext | null>(null);
  const [knowledgeArticles, setKnowledgeArticles] = useState<CareerKnowledgeArticle[] | null>(null);
  const [knowledgeError, setKnowledgeError] = useState(false);
  const [marketOverview, setMarketOverview] = useState<MarketOverviewResponse | null>(null);
  const [marketError, setMarketError] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);
  const [demoMessage, setDemoMessage] = useState("");
  const [cashflow, setCashflow] = useState<MonthCashflow | null>(null);

  useEffect(() => {
    let active = true;
    api.get<MonthCashflow>(`/cashflow/summary?month=${monthKey()}`).then((r) => { if (active) setCashflow(r); }).catch(() => undefined);
    return () => { active = false; };
  }, []);

  const loadGuardianState = useCallback(() => {
    setLoading(true);
    setError("");
    api.get<GuardianStateResponse>("/guardian/state")
      .then(setGuardianState)
      .catch((err: Error) => setError(err.message || "守护状态暂时无法读取"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    let active = true;
    api.get<GuardianStateResponse>("/guardian/state")
      .then((response) => { if (active) setGuardianState(response); })
      .catch((err: Error) => { if (active) setError(err.message || "守护状态暂时无法读取"); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;

    async function loadHomepageContext() {
      let profileResult: ProfileContext | null = null;
      try {
        profileResult = await api.get<ProfileContext | null>("/profiles/");
        if (active) setProfile(profileResult);
      } catch {
        if (active) setProfile(null);
      }

      const targetRole = profileResult?.target_roles?.map((item) => item.trim()).find(Boolean);
      const marketPath = targetRole
        ?`/market/insights/overview?job_family=${encodeURIComponent(targetRole)}`
        :"/market/insights/overview";

      const [knowledgeResult, marketResult] = await Promise.allSettled([
        api.get<CareerKnowledgeArticle[]>("/knowledge/"),
        api.get<MarketOverviewResponse>(marketPath),
      ]);
      if (!active) return;

      if (knowledgeResult.status === "fulfilled") {
        setKnowledgeArticles(knowledgeResult.value);
        setKnowledgeError(false);
      } else {
        setKnowledgeArticles([]);
        setKnowledgeError(true);
      }

      if (marketResult.status === "fulfilled") {
        setMarketOverview(marketResult.value);
        setMarketError(false);
      } else {
        setMarketOverview(null);
        setMarketError(true);
      }
    }

    void loadHomepageContext();
    return () => { active = false; };
  }, []);

  const primaryState = useMemo(() => {
    if (!guardianState?.primary_domain) return null;
    return guardianState.domains.find((item) => item.domain === guardianState.primary_domain) ?? null;
  }, [guardianState]);

  const growthState = useMemo(
    () => guardianState?.domains.find((item) => item.domain === "growth") ?? null,
    [guardianState],
  );
  const choiceState = useMemo(
    () => decisionSignal(guardianState?.domains ?? []),
    [guardianState],
  );

  const attentionCount = guardianState?.domains.filter((item) => item.status === "attention").length ?? 0;
  const greeting = useMemo(() => timeGreeting(), []);
  const currentCareerStage = careerStageFromProfile(profile?.career_stage);
  const actionablePrimaryState = primaryState && ["active", "attention"].includes(primaryState.status) ? primaryState : null;
  const hasCompletedState = guardianState?.domains.some((item) => item.status === "complete") ?? false;
  const marketTopDirection = marketOverview?.job_families.find((item) => !["其他", "未知", "未分类"].includes(item.name)) ?? marketOverview?.job_families[0] ?? null;

  async function loadDemoJourney() {
    setDemoLoading(true);
    setDemoMessage("");
    try {
      const response = await api.post<{ created: boolean; message: string }>("/guardian/demo-journey");
      setDemoMessage(response.message);
      loadGuardianState();
    } catch (demoError) {
      setDemoMessage(demoError instanceof Error ? demoError.message : "脱敏案例载入失败");
    } finally {
      setDemoLoading(false);
    }
  }

  const todoStates = (guardianState?.domains ?? [])
    .filter((item) => item.status === "attention" || item.status === "active")
    .sort((a, b) => (a.status === "attention" ? 0 : 1) - (b.status === "attention" ? 0 : 1));
  const now = new Date();
  const dateMeta = `${now.toLocaleDateString("zh-CN", { month: "long", day: "numeric", weekday: "short" })} · ${currentCareerStage ?? "阶段待确认"}`;
  const summaryLine = error
    ? "状态读取失败，已保存的记录不受影响。"
    : loading
      ? "正在读取各模块状态。"
      : todoStates.length === 0
        ? hasCompletedState ? "当前没有待处理事项，已完成的结论都已保存。" : "当前没有待处理事项。可以从一条真实岗位或一份工资条开始。"
        : `有 ${todoStates.length} 件事待处理${attentionCount ? `，其中 ${attentionCount} 件需要先确认` : ""}。${actionablePrimaryState ? `最紧要的是：${actionablePrimaryState.title}` : ""}`;
  const monthLabel = `${now.getMonth() + 1}月`;

  return (
    <div className="min-w-0 space-y-9">
      <PageHeader
        meta={dateMeta}
        title={`${greeting}${username ? `，${username}` : ""}`}
        description={summaryLine}
      />

      <section aria-labelledby="todo-title">
        <SectionHeader title={<span id="todo-title">待处理</span>} count={loading ? undefined : todoStates.length} action={
          <button type="button" onClick={() => void loadDemoJourney()} disabled={demoLoading} className="text-xs text-[var(--color-text-muted)] underline underline-offset-4 hover:text-[var(--color-primary)] disabled:opacity-60">
            {demoLoading ? "正在载入" : "载入脱敏案例"}
          </button>
        } />
        {loading && <StateSkeleton />}
        {!loading && error && (
          <EmptyState text={`状态读取失败：${error}`} action={<Button variant="secondary" size="sm" onClick={loadGuardianState}>重新读取</Button>} />
        )}
        {!loading && !error && todoStates.length === 0 && (
          <EmptyState text="没有待处理事项。" action={<ButtonLink href={guardianDomainMeta.opportunity.href} variant="secondary" size="sm">看看真实岗位</ButtonLink>} />
        )}
        {!loading && !error && todoStates.length > 0 && (
          <Panel>
            {todoStates.map((state, index) => (
              <ListItem
                key={state.domain}
                leading={<span className={`h-1.5 w-1.5 shrink-0 rounded-full ${state.status === "attention" ? "bg-[var(--color-primary)]" : "bg-[var(--color-border-strong)]"}`} aria-hidden="true" />}
                title={state.title}
                description={`${state.label.replace("守护", "")} · ${state.summary}`}
                trailing={<ButtonLink href={state.primary_action_href} variant={index === 0 ? "primary" : "secondary"} size="sm">{state.primary_action || domainActionLabel[state.domain]}</ButtonLink>}
              />
            ))}
          </Panel>
        )}
        {demoMessage && <p className="mt-2 text-xs text-[var(--color-text-muted)]" aria-live="polite">{demoMessage}</p>}
      </section>

      <div className="grid grid-cols-1 gap-9 lg:grid-cols-[minmax(0,608fr)_minmax(0,440fr)] lg:gap-8">
        <div className="min-w-0 space-y-9">
        <section aria-labelledby="month-title">
          <SectionHeader title={<span id="month-title">本月收支</span>} extra={monthLabel} action={<TextLink href="/income">去收支</TextLink>} />
          <StatGrid cols={3}>
            <StatNumber label="已确认收入" value={cashflow ? `¥${formatAmount(Number(cashflow.income))}` : "—"} note={cashflow ? `已确认 ${cashflow.confirmed_count} 笔` : "读取中"} />
            <StatNumber label="已确认支出" value={cashflow ? `¥${formatAmount(Number(cashflow.expense))}` : "—"} />
            <StatNumber label="结余" value={cashflow ? `¥${formatAmount(Number(cashflow.net))}` : "—"} tone={cashflow && Number(cashflow.net) < 0 ? "danger" : "positive"} />
          </StatGrid>
          {cashflow && cashflow.pending_count > 0 && <p className="mt-2 text-xs text-[var(--color-text-muted)]">还有 {cashflow.pending_count} 笔流水待你确认，确认后结余会更准。</p>}
        </section>
      <section aria-labelledby="signal-title">
          <SectionHeader title={<span id="signal-title">近期信号</span>} />
          <div className="flex flex-col gap-2 rounded-[8px] bg-[var(--color-bg-warm)] px-4 py-3.5 text-[13px] text-[var(--color-text-secondary)] sm:flex-row sm:items-center sm:justify-between">
            <span>
              {marketOverview && marketOverview.availability !== "unavailable"
                ? marketOverview.availability === "insufficient_sample"
                  ? marketOverview.note ?? "当前样本不足，暂不生成趋势结论。"
                  : marketOverview.scope === "job_family"
                    ? `${marketOverview.scope_label}：${marketOverview.job_count.toLocaleString("zh-CN")} 条历史岗位，覆盖 ${marketOverview.company_count.toLocaleString("zh-CN")} 家企业、${marketOverview.city_count.toLocaleString("zh-CN")} 个城市。${marketWindowLabel(marketOverview.window_end)}（${marketModeLabel(marketOverview.data_mode)}）。`
                    : `样本共 ${marketOverview.job_count.toLocaleString("zh-CN")} 条历史岗位${marketTopDirection ? `，其中${marketTopDirection.name}最多（${marketTopDirection.count.toLocaleString("zh-CN")} 条）` : ""}，覆盖 ${marketOverview.company_count.toLocaleString("zh-CN")} 家企业、${marketOverview.city_count.toLocaleString("zh-CN")} 个城市。${marketWindowLabel(marketOverview.window_end)}（${marketModeLabel(marketOverview.data_mode)}）。`
                : marketError || marketOverview?.availability === "unavailable" ? "市场数据暂时不可用。" : "正在读取岗位市场数据。"}
            </span>
            <TextLink href="/opportunity" className="shrink-0">看看机会</TextLink>
          </div>
          {growthState && <p className="mt-3 text-xs text-[var(--color-text-muted)]">成长记录：{growthState.title}（{formatRecordTime(growthState.updated_at)}）{choiceState ? ` · ${choiceState.label.replace("守护", "")}：${choiceState.title}` : ""}</p>}
        </section>
        </div>

        <section aria-labelledby="domains-title">
          <SectionHeader title={<span id="domains-title">五个方面</span>} />
          <Panel>
            {(guardianState?.domains ?? []).map((state) => (
              <Link key={state.domain} href={guardianDomainMeta[state.domain].href} className="flex items-center gap-3 border-b border-[var(--color-border-light)] px-4 py-2.5 text-sm last:border-b-0 hover:bg-[var(--color-bg-subtle)]">
                <span className="w-9 shrink-0 font-medium text-[var(--color-text)]">{state.label.replace("守护", "")}</span>
                <span className="min-w-0 flex-1 truncate text-[var(--color-text-secondary)]" title={state.title}>{state.title}</span>
                <Tag tone={statusTone[state.status]}>{statusLabel[state.status]}</Tag>
              </Link>
            ))}
            {!guardianState && <p className="px-4 py-3 text-sm text-[var(--color-text-muted)]">{loading ? "读取中" : "暂无状态"}</p>}
          </Panel>
        </section>
      </div>


      <details className="group border-t border-[var(--color-border)] pt-6">
        <summary className="flex cursor-pointer list-none items-baseline justify-between text-base font-semibold text-[var(--color-text)]">
          <span>职业阶段与对应资料<span className="ml-2 text-[13px] font-normal text-[var(--color-text-muted)]">{currentCareerStage ? `当前：${currentCareerStage}` : "6 个阶段"}</span></span>
          <span className="text-[13px] font-medium text-[var(--color-primary)] group-open:hidden">展开</span>
          <span className="hidden text-[13px] font-medium text-[var(--color-primary)] group-open:inline">收起</span>
        </summary>
        <div className="mt-6">
          <CareerStageCompanion
            articles={knowledgeArticles}
            currentStage={currentCareerStage}
            loadFailed={knowledgeError}
          />
        </div>
      </details>
    </div>
  );
}
