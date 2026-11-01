"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { JobDetailResponse, JobFact, MarketDataMode } from "@/types/market";

const modeMeta: Record<MarketDataMode, { label: string; className: string }> = {
  live: { label: "实时岗位", className: "bg-[var(--color-primary-soft)] text-[var(--color-primary-dark)]" },
  historical: { label: "市场岗位", className: "bg-[var(--color-bg-subtle)] text-[var(--color-text-secondary)]" },
  fixture: { label: "脱敏演示", className: "bg-[var(--color-bg-warm)] text-[var(--color-primary-dark)]" },
  unknown: { label: "来源不可用", className: "bg-[var(--color-bg-warm)] text-[var(--color-text-secondary)]" },
};

interface ResumeVersion {
  id: number;
  version_number: number;
  display_name: string;
  extracted_skills: string[];
  is_active: boolean;
}

interface OpportunityGuardResponse {
  event_id: number;
  analysis_id: number;
  analysis_mode: "ai" | "rules";
  match_score: number;
  scoring_version: string;
  score_breakdown: {
    direction?: number;
    background?: number;
    skills?: number;
    passed_gates?: string[];
    unmet_gates?: string[];
    unstated_gates?: string[];
    unstated_label?: string;
    excluded?: string[];
    max?: { direction?: number; background?: number; skills?: number };
    hard_gate_failed?: boolean;
    hard_gate_cap?: number;
    method?: string;
  };
  matched_skills: string[];
  missing_skills: string[];
  strengths: string[];
  risks: string[];
  suggestions: string[];
  summary: string;
  reused: boolean;
}

interface JobTarget {
  id: number;
  job_id: string;
  status: "saved" | "target";
  resume_version_id: number | null;
}

const GUARD_PROGRESS = ["正在读取岗位事实和简历版本", "正在逐项核对岗位要求与简历证据", "正在区分已有基础、可补强能力和硬门槛", "正在整理更自然的判断与下一步建议", "正在保存守护结果，很快就好"];

function GuardProgress({ startedAt }: { startedAt: number }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => { const timer = window.setInterval(() => setNow(Date.now()), 1000); return () => window.clearInterval(timer); }, []);
  const elapsed = Math.max(0, Math.floor((now - startedAt) / 1000));
  const index = elapsed < 4 ? 0 : elapsed < 12 ? 1 : elapsed < 24 ? 2 : elapsed < 40 ? 3 : 4;
  return <div className="mt-3 rounded-[10px] bg-[var(--color-bg-subtle)] px-4 py-3 text-sm text-[var(--color-text-secondary)]" role="status" aria-live="polite"><div className="flex items-center gap-3"><span className="h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-[var(--color-border)] border-t-[var(--color-border-strong)]" /><span className="font-medium">{GUARD_PROGRESS[index]}</span></div><p className="mt-1 pl-7 text-xs text-[var(--color-text-secondary)]">已进行 {elapsed} 秒，可以先看页面其他内容；完成后结果会保存，下次回来仍能看到。</p></div>;
}

function money(value: number | null) {
  return value == null ? "待确认" : `¥${value.toLocaleString("zh-CN")}`;
}

function salaryText(job: JobFact, months: number | null) {
  if (job.salary_min == null && job.salary_max == null) return "薪资待确认";
  const period = job.salary_period === "month" ? "月" : job.salary_period === "year" ? "年" : job.salary_period;
  return `${money(job.salary_min)} - ${money(job.salary_max)} / ${period}${months ?` · ${months} 薪` : ""}`;
}

function dateTime(value: string | null | undefined) {
  if (!value) return "时间未提供";
  return new Intl.DateTimeFormat("zh-CN", { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));
}

function recruitmentLabel(value: JobFact["recruitment_type"]) {
  if (value === "campus") return "校招";
  if (value === "internship") return "实习";
  if (value === "social") return "社招";
  return "招聘类型待确认";
}

function safeExternalUrl(value: string | null) {
  if (!value) return null;
  try {
    const url = new URL(value);
    return url.protocol === "https:" || url.protocol === "http:" ? url.toString() : null;
  } catch {
    return null;
  }
}

function TextSection({ title, children }: { title: string; children: string }) {
  return (
    <section>
      <h2 className="text-base font-semibold">{title}</h2>
      <p className="mt-3 whitespace-pre-wrap text-[15px] leading-8 text-[var(--color-text-secondary)]">{children}</p>
    </section>
  );
}

function AnalysisList({ title, items, tone }: { title: string; items: string[]; tone: "good" | "warn" | "neutral" }) {
  const style = tone === "good" ? "bg-[var(--color-primary-soft)] text-[var(--color-primary-dark)]" : tone === "warn" ? "bg-[var(--color-bg-warm)] text-[var(--color-primary-dark)]" : "bg-[var(--color-bg-warm)] text-[var(--color-text-secondary)]";
  return (
    <article className={`rounded-[10px] p-5 ${style}`}>
      <h3 className="font-semibold">{title}</h3>
      {items.length > 0 ? <ul className="mt-3 space-y-2 text-sm leading-6">{items.map((item, index) => <li key={`${item}-${index}`} className="flex gap-2"><span aria-hidden="true">{tone === "good" ? "✓" : "·"}</span><span>{item}</span></li>)}</ul> : <p className="mt-3 text-sm opacity-70">暂无稳定结论</p>}
    </article>
  );
}

export default function JobDetailWorkspace({ jobId, listScore = null }: { jobId: string; listScore?: number | null }) {
  const [detail, setDetail] = useState<JobDetailResponse | null>(null);
  const [resumes, setResumes] = useState<ResumeVersion[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [guardStartedAt, setGuardStartedAt] = useState<number | null>(null);
  const [guardResult, setGuardResult] = useState<OpportunityGuardResponse | null>(null);
  const [targetRecord, setTargetRecord] = useState<JobTarget | null>(null);
  const [targetBusy, setTargetBusy] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.allSettled([
      api.get<JobDetailResponse>(`/market/jobs/${encodeURIComponent(jobId)}`),
      api.get<ResumeVersion[]>("/resumes/"),
      api.get<JobTarget[]>("/opportunity/targets"),
    ]).then(([detailResult, resumeResult, targetResult]) => {
      if (!active) return;
      if (detailResult.status === "fulfilled") setDetail(detailResult.value);
      else setError(detailResult.reason instanceof Error ? detailResult.reason.message : "岗位详情读取失败");
      if (resumeResult.status === "fulfilled") {
        setResumes(resumeResult.value);
        const activeResume = resumeResult.value.find((resume) => resume.is_active) ?? resumeResult.value[0];
        setSelectedResumeId(activeResume?.id ?? null);
      }
      if (targetResult.status === "fulfilled") setTargetRecord(targetResult.value.find((item) => item.job_id === jobId) ?? null);
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [jobId]);

  useEffect(() => {
    if (selectedResumeId == null) return;
    let active = true;
    api.get<OpportunityGuardResponse | null>(`/opportunity/guard?job_id=${encodeURIComponent(jobId)}&resume_version_id=${selectedResumeId}`)
      .then((result) => { if (active && result) setGuardResult(result); })
      .catch(() => undefined);
    return () => { active = false; };
  }, [jobId, selectedResumeId]);

  async function startGuarding() {
    if (!detail || selectedResumeId == null) return;
    setSaving(true);
    setGuardStartedAt(Date.now());
    setError("");
    try {
      const result = await api.post<OpportunityGuardResponse>("/opportunity/guard", {
        job_id: detail.job.job_id,
        resume_version_id: selectedResumeId,
        force_refresh: true,
      });
      setGuardResult(result);
      window.setTimeout(() => document.getElementById("resume-analysis")?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
    } catch (saveError) {
      setError(saveError instanceof Error ? saveError.message : "无法创建机会事件");
    } finally {
      setSaving(false);
      setGuardStartedAt(null);
    }
  }

  async function saveIntent(intent: "saved" | "target") {
    if (!detail) return;
    setTargetBusy(true);
    setError("");
    try {
      const record = await api.post<JobTarget>("/opportunity/targets", {
        job_id: detail.job.job_id,
        status: intent,
        resume_version_id: intent === "target" ? selectedResumeId : null,
      });
      setTargetRecord(record);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "岗位意向保存失败");
    } finally {
      setTargetBusy(false);
    }
  }

  if (loading) return <div className="h-96 animate-pulse rounded-[10px] bg-white" aria-label="正在读取岗位详情" />;
  if (!detail) return <div className="space-y-5"><Link href="/opportunity" className="text-sm text-[var(--color-primary-dark)]">← 返回岗位列表</Link><div className="text-[var(--color-danger)]">{error || "岗位不存在或暂不提供展示"}</div></div>;

  const job = detail.job;
  const companyFacts = [detail.company.industry, detail.company.company_type, detail.company.size_range, detail.company.headquarters].filter(Boolean);
  const companyWebsite = safeExternalUrl(detail.company.website_url);
  const careerPage = safeExternalUrl(detail.company.career_page_url);
  const applyUrl = safeExternalUrl(detail.apply_url || detail.detail_url);
  const selectedResume = resumes.find((resume) => resume.id === selectedResumeId) ?? null;
  const jobConditions = [
    ["学历", detail.education_requirement || detail.education_level], ["经验", detail.experience_requirement],
    ["专业", detail.major_requirement], ["部门", detail.department], ["职类", detail.job_category],
    ["用工", detail.employment_type], ["职级", detail.job_level], ["语言", detail.language_requirement],
    ["证书", detail.certificate_requirement],
  ].filter((item): item is [string, string] => Boolean(item[1]));

  return (
    <div className="space-y-6 pb-10">
      <nav className="text-sm" aria-label="岗位详情导航">
        <Link href="/opportunity" className="text-[var(--color-text-secondary)] hover:text-[var(--color-primary-dark)]">← 返回岗位列表</Link>
      </nav>

      <section className="overflow-hidden rounded-[10px] border border-[var(--color-border-light)] bg-white">
        <div className="grid lg:grid-cols-[1fr_22rem]">
          <div className="p-6 md:p-8 lg:p-10">
            <div className="flex flex-wrap items-center gap-2"><span className={`rounded-[6px] px-3 py-1 text-xs font-medium ${modeMeta[detail.data_mode].className}`}>{modeMeta[detail.data_mode].label}</span><span className="rounded-[6px] bg-[var(--color-bg-warm)] px-3 py-1 text-xs text-[var(--color-text-secondary)]">{recruitmentLabel(job.recruitment_type)}</span><span className="rounded-[6px] bg-[var(--color-bg-warm)] px-3 py-1 text-xs text-[var(--color-text-secondary)]">投递前确认招聘状态</span></div>
            <p className="mt-6 font-medium text-[var(--color-primary-dark)]">{job.company_name}</p>
            <h1 className="text-2xl mt-2 max-w-4xl font-bold leading-[34px]">{job.title}</h1>
            <p className="mt-2 text-2xl font-semibold text-[var(--color-text)] text-sm">{salaryText(job, detail.salary_months)}</p>
            <div className="mt-6 grid gap-3 sm:grid-cols-3">
              <div className="rounded-[10px] bg-[var(--color-bg-warm)] p-4"><p className="text-xs text-[var(--color-text-muted)]">工作城市</p><p className="mt-1 text-sm font-medium">{job.city || "待确认"}</p></div>
              <div className="rounded-[10px] bg-[var(--color-bg-warm)] p-4"><p className="text-xs text-[var(--color-text-muted)]">具体地点</p><p className="mt-1 line-clamp-2 text-sm font-medium">{detail.address || detail.location_text || "待确认"}</p></div>
              <div className="rounded-[10px] bg-[var(--color-bg-warm)] p-4"><p className="text-xs text-[var(--color-text-muted)]">最后观察</p><p className="mt-1 text-sm font-medium">{dateTime(detail.last_seen_at)}</p></div>
            </div>
          </div>

          <aside className="border-t border-[var(--color-border-light)] bg-[var(--color-bg-warm)] p-6 lg:border-l lg:border-t-0 lg:p-7">
            <p className="text-xs font-semibold text-[var(--color-primary-dark)]">机会</p>
            <h2 className="text-base mt-2 font-semibold">用简历核对这份 JD</h2>
            <p className="mt-2 text-sm leading-6 text-[var(--color-text-secondary)]">得到能力证据、差距和需要向招聘方确认的问题。</p>
            {listScore != null && !guardResult && <div className="mt-4 rounded-[10px] bg-white px-3 py-2 text-xs text-[var(--color-text-secondary)]"><span className="font-semibold text-[var(--color-primary-dark)]">证据匹配度 {listScore}%</span><span className="ml-1">与详情分析采用相同评分口径。</span></div>}
            <div className="mt-5 grid grid-cols-2 gap-2">
              <button type="button" onClick={() => void saveIntent("saved")} disabled={targetBusy || targetRecord?.status === "target"} className={`rounded-[10px] border px-3 py-2.5 text-sm font-medium disabled:opacity-60 ${targetRecord?.status === "saved" ? "border-[var(--color-primary)] bg-white text-[var(--color-primary-dark)]" : "border-[var(--color-border)] bg-white text-[var(--color-text-secondary)]"}`}>{targetRecord?.status === "saved" ? "已收藏" : "收藏岗位"}</button>
              <button type="button" onClick={() => void saveIntent("target")} disabled={targetBusy} className={`rounded-[10px] px-3 py-2.5 text-sm font-medium disabled:opacity-60 ${targetRecord?.status === "target" ? "bg-[var(--color-primary-selected)] text-[var(--color-primary-dark)]" : "bg-[var(--color-primary)] text-white"}`}>{targetRecord?.status === "target" ? "已设为目标" : "设为目标"}</button>
            </div>
            {targetRecord?.status === "target" && <div className="mt-3 grid grid-cols-2 gap-2"><Link href="/opportunity?view=prep" className="rounded-[10px] border border-[var(--color-primary)] bg-white px-3 py-2 text-center text-sm font-medium text-[var(--color-primary-dark)]">生成能力路线 →</Link><Link href="/opportunity?view=prep" className="rounded-[10px] border border-[var(--color-primary)] bg-white px-3 py-2 text-center text-sm font-medium text-[var(--color-primary-dark)]">微调投递简历 →</Link></div>}
            {targetRecord?.status === "saved" && <Link href="/opportunity?view=prep" className="mt-3 flex justify-center text-xs font-medium text-[var(--color-primary-dark)] hover:underline">在“我的准备”里查看收藏 →</Link>}
            {resumes.length > 0 ? <>
              <label className="mt-5 block text-xs text-[var(--color-text-muted)]" htmlFor="resume-version">分析所用简历</label>
              <select id="resume-version" value={selectedResumeId ?? ""} onChange={(event) => { setSelectedResumeId(Number(event.target.value)); setGuardResult(null); }} className="mt-1 w-full rounded-[10px] border border-[var(--color-border)] bg-white px-3 py-3 text-sm">{resumes.map((resume) => <option key={resume.id} value={resume.id}>v{resume.version_number} · {resume.display_name}{resume.is_active ? "（当前）" : ""}</option>)}</select>
              <button type="button" onClick={() => void startGuarding()} disabled={saving || selectedResumeId == null} className="btn-primary mt-4 w-full disabled:cursor-wait disabled:opacity-60">{saving ? "分析进行中" : guardResult ? "重新分析" : `分析简历 v${selectedResume?.version_number ?? "-"} 并加入守护`}</button>
              {saving && guardStartedAt !== null && <GuardProgress startedAt={guardStartedAt} />}
              {guardResult && <Link href={`/events/${guardResult.event_id}`} className="mt-3 flex justify-center text-sm font-medium text-[var(--color-primary-dark)] hover:underline">查看守护事件 →</Link>}
              <p className="mt-4 text-xs leading-5 text-[var(--color-text-muted)]">AI 结果是待你确认的辅助草稿；不可用时会明确降级为规则核对，不代表录用概率。</p>
            </> : <div className="mt-5 rounded-[10px] bg-white p-4 text-sm leading-6 text-[var(--color-text-secondary)]"><p>还没有可用的简历版本。</p><Link href="/profile" className="mt-2 inline-flex font-medium text-[var(--color-primary-dark)] underline underline-offset-4">前往个人中心添加简历 →</Link></div>}
            {applyUrl && <a href={applyUrl} target="_blank" rel="noreferrer" className="mt-4 flex w-full justify-center rounded-[10px] border border-[var(--color-border)] bg-white px-4 py-3 text-sm font-medium text-[var(--color-primary-dark)]">查看原始岗位 / 投递</a>}
          </aside>
        </div>
        {error && <p className="border-t border-[var(--color-danger)]/30 bg-[var(--color-danger-light)] px-6 py-3 text-sm text-[var(--color-danger)] md:px-10" role="alert">{error}</p>}
      </section>

      <section className="grid gap-5 xl:grid-cols-[1.35fr_0.65fr]">
        <article className="rounded-[10px] border border-[var(--color-border-light)] bg-white p-6 md:p-8">
          <div className="space-y-8 divide-y divide-[var(--color-border-light)]">
            <TextSection title="岗位职责">{detail.responsibilities || detail.description || "原始岗位没有提供足够的职责描述，建议向招聘方确认。"}</TextSection>
            <div className="pt-8"><TextSection title="任职要求">{detail.requirements || "原始岗位没有单独提供任职要求，不能据此推断学历或经验门槛。"}</TextSection>{job.skills.length > 0 && <div className="mt-5 flex flex-wrap gap-2">{job.skills.map((skill) => <span key={skill} className="tag tag-primary">{skill}</span>)}</div>}</div>
            {detail.benefits && <div className="pt-8"><TextSection title="福利与工作安排">{detail.benefits}</TextSection>{detail.work_time && <p className="mt-3 text-sm text-[var(--color-text-secondary)]">工作时间：{detail.work_time}</p>}</div>}
          </div>
        </article>

        <div className="space-y-5">
          <article className="rounded-[10px] border border-[var(--color-border-light)] bg-white p-6">
            <h2 className="text-base font-semibold">岗位明确条件</h2>
            {jobConditions.length > 0 ? <dl className="mt-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-1">{jobConditions.map(([label, value]) => <div key={label}><dt className="text-xs text-[var(--color-text-muted)]">{label}</dt><dd className="mt-1 text-sm leading-6 text-[var(--color-text-secondary)]">{value}</dd></div>)}</dl> : <p className="mt-4 text-sm leading-6 text-[var(--color-text-muted)]">原始岗位未结构化填写学历、经验或专业条件，请以任职要求原文为准。</p>}
          </article>
          <article className="rounded-[10px] border border-[var(--color-border-light)] bg-white p-6">
            <h2 className="text-base font-semibold">企业信息</h2>
            <p className="mt-4 font-medium">{detail.company.name}</p>
            {companyFacts.length > 0 && <p className="mt-2 text-sm leading-6 text-[var(--color-text-secondary)]">{companyFacts.join(" · ")}</p>}
            {detail.company.description && <p className="mt-4 line-clamp-4 text-sm leading-6 text-[var(--color-text-secondary)]">{detail.company.description}</p>}
            <div className="mt-4 flex flex-wrap gap-3 text-sm">{companyWebsite && <a href={companyWebsite} target="_blank" rel="noreferrer" className="text-[var(--color-primary-dark)] underline underline-offset-4">企业官网</a>}{careerPage && <a href={careerPage} target="_blank" rel="noreferrer" className="text-[var(--color-primary-dark)] underline underline-offset-4">招聘官网</a>}</div>
          </article>
        </div>
      </section>

      <section id="resume-analysis" className="scroll-mt-24 rounded-[10px] border border-[var(--color-border-light)] bg-white p-6 md:p-8" aria-labelledby="resume-analysis-title">
        <div className="flex flex-wrap items-start justify-between gap-4"><div><p className="text-xs font-semibold text-[var(--color-primary-dark)]">简历与岗位差距</p><h2 id="resume-analysis-title" className="text-base mt-1 font-semibold">这份机会适合我吗？</h2></div><Link href="/profile" className="text-sm font-medium text-[var(--color-primary-dark)] hover:underline">管理简历</Link></div>
        {guardResult ? <>
          <div className="mt-6 grid gap-5 md:grid-cols-[10rem_1fr] md:items-center"><div><p className="text-xs text-[var(--color-text-muted)]">综合证据匹配度</p><p className="mt-1 text-[28px] font-semibold">{guardResult.match_score}%</p><p className="mt-1 text-xs text-[var(--color-text-muted)]">不是录用概率</p></div><div><div className="h-2.5 overflow-hidden rounded-full bg-white"><div className={`h-full rounded-full ${guardResult.score_breakdown.hard_gate_failed ? "bg-[#b42318]" : "bg-[var(--color-primary)]"}`} style={{ width: `${guardResult.match_score}%` }} /></div>{guardResult.score_breakdown.hard_gate_failed && <p role="alert" className="mt-3 rounded-[8px] border border-[#f1c0bb] bg-[#fdf1f0] px-3 py-2 text-sm font-medium text-[#b42318]">硬门槛未满足：{guardResult.score_breakdown.unmet_gates?.join("、")}。总分最高 {guardResult.score_breakdown.hard_gate_cap ?? 40}，先向招聘方确认能否放宽，再决定是否投入准备。</p>}<div className="mt-3 flex flex-wrap gap-2 text-xs"><ScoreChips breakdown={guardResult.score_breakdown} /></div><p className="mt-3 text-sm leading-6 text-[var(--color-text-secondary)]">{guardResult.summary}</p><p className="mt-1 text-xs text-[var(--color-text-muted)]">统一评分由系统按固定权重计算，AI 只解释证据和建议。</p></div></div>
          <div className="mt-5 grid gap-4 md:grid-cols-2 xl:grid-cols-4"><AnalysisList title="你已经带来的底气" items={guardResult.strengths.length > 0 ? guardResult.strengths : guardResult.matched_skills.map((skill) => `你已经有 ${skill} 的相关证据`)} tone="good" /><AnalysisList title="还可以补强的地方" items={guardResult.missing_skills.map((skill) => `${skill}：当前简历暂未体现，不代表你没有`)} tone="warn" /><AnalysisList title="值得再确认" items={guardResult.risks} tone="neutral" /><AnalysisList title="接下来可以这样做" items={guardResult.suggestions} tone="neutral" /></div>
        </> : <div className="mt-6 rounded-[10px] border border-dashed border-[var(--color-border)] bg-[var(--color-bg-warm)] p-6 text-sm leading-6 text-[var(--color-text-secondary)]">{resumes.length > 0 ? "在上方选择简历并主动开始分析后，这里会按证据、缺口、风险和行动四部分展示结果。" : "先在个人中心保存一份简历，再回到岗位详情进行针对性分析。"}</div>}
      </section>

      <details className="group rounded-[10px] border border-[var(--color-border-light)] bg-white">
        <summary className="flex cursor-pointer list-none items-center justify-between gap-4 px-6 py-5"><span><span className="font-semibold">来源与时效</span><span className="ml-3 text-xs text-[var(--color-text-muted)]">首次 {dateTime(detail.first_seen_at)} · 最后 {dateTime(detail.last_seen_at)}</span></span><span className="text-sm text-[var(--color-primary-dark)] group-open:hidden">展开查看</span><span className="hidden text-sm text-[var(--color-primary-dark)] group-open:inline">收起</span></summary>
        <div className="border-t border-[var(--color-border-light)] px-6 py-5"><div className="grid gap-3 md:grid-cols-2">{job.sources.map((source) => { const sourceUrl = safeExternalUrl(source.source_url); return <div key={source.source_id} className="rounded-[10px] bg-[var(--color-bg-warm)] p-4"><div className="flex flex-wrap items-center justify-between gap-2"><p className="text-sm font-medium">{source.source_name}</p><span className="text-xs text-[var(--color-text-muted)]">{dateTime(source.observed_at)}</span></div>{sourceUrl ? <a href={sourceUrl} target="_blank" rel="noreferrer" className="mt-2 block break-all text-xs text-[var(--color-primary-dark)] underline underline-offset-4">查看原始来源</a> : <p className="mt-2 text-xs text-[var(--color-text-muted)]">来源地址未公开</p>}</div>; })}</div></div>
      </details>
    </div>
  );
}


function ScoreChips({ breakdown }: { breakdown: OpportunityGuardResponse["score_breakdown"] }) {
  const maxima = breakdown.max ?? { direction: 35, background: 30, skills: 35 };
  const unstatedLabel = breakdown.unstated_label ?? "JD未写，需确认";
  const unmet = breakdown.unmet_gates ?? [];
  const unstated = breakdown.unstated_gates ?? [];
  const chip = (label: string, value: number | undefined, max: number | undefined) => (
    max ? <span key={label} className="rounded-[6px] bg-white px-2.5 py-1">{label} {value ?? 0}/{max}</span>
      : <span key={label} title="JD 没有写明这一项，不计入分母" className="rounded-[6px] border border-dashed border-[var(--color-border)] bg-white px-2.5 py-1 text-[var(--color-text-muted)]">{label}：{unstatedLabel}</span>
  );
  return (
    <div className="mt-3 flex flex-wrap gap-2 text-xs">
      {chip("方向", breakdown.direction, maxima.direction)}
      {chip("背景门槛", breakdown.background, maxima.background)}
      {chip("技能证据", breakdown.skills, maxima.skills)}
      {unmet.length > 0 && <span className="rounded-[6px] bg-[#fdf1f0] px-2.5 py-1 font-medium text-[#b42318]">未满足：{unmet.join("、")}</span>}
      {unstated.length > 0 && maxima.background ? <span className="rounded-[6px] border border-dashed border-[var(--color-border)] bg-white px-2.5 py-1 text-[var(--color-text-muted)]">{unstated.join("、")}：{unstatedLabel}</span> : null}
    </div>
  );
}
