"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

interface TargetJob {
  id: number;
  job_id: string;
  status: "saved" | "target";
  job_snapshot: { title?: string; company_name?: string; city?: string | null } | null;
  advice_summary: string | null;
}

/** 决策模块里展示机会守护的目标岗位：拿到对应 Offer 时可以直接带着目标去核对。 */
export default function DecisionTargetJobs() {
  const [targets, setTargets] = useState<TargetJob[] | null>(null);

  useEffect(() => {
    let active = true;
    api.get<TargetJob[]>("/opportunity/targets")
      .then((result) => { if (active) setTargets(result.filter((item) => item.status === "target")); })
      .catch(() => { if (active) setTargets([]); });
    return () => { active = false; };
  }, []);

  if (!targets || targets.length === 0) return null;
  return (
    <section aria-labelledby="decision-targets-title" className="mb-4 rounded-[10px] border border-[var(--color-border-light)] bg-white px-5 py-3">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 id="decision-targets-title" className="text-sm font-semibold"><span className="mr-2 text-xs text-[var(--color-primary-dark)]">来自机会</span>你正在准备的 {targets.length} 个目标岗位</h2>
        </div>
        <Link href="/opportunity?view=prep" className="text-sm text-[var(--color-primary-dark)] hover:underline">查看准备进度 →</Link>
      </div>
      <ul className="mt-1 divide-y divide-[var(--color-border-light)]">
        {targets.map((target) => (
          <li key={target.id} className="flex flex-wrap items-center justify-between gap-3 py-2">
            <div className="min-w-0">
              <p className="font-medium">{target.job_snapshot?.title ?? "目标岗位"}<span className="ml-2 text-sm font-normal text-[var(--color-text-muted)]">{target.job_snapshot?.company_name}{target.job_snapshot?.city ? ` · ${target.job_snapshot.city}` : ""}</span></p>
              {target.advice_summary && <p className="mt-1 line-clamp-1 max-w-[72ch] text-xs text-[var(--color-text-secondary)]">{target.advice_summary}</p>}
            </div>
            <div className="flex shrink-0 gap-2">
              <Link href={`/opportunity/jobs/${encodeURIComponent(target.job_id)}`} className="rounded-[8px] border border-[var(--color-border)] px-3 py-1.5 text-sm">岗位与匹配</Link>
              <Link href={`/offer/new?targetId=${target.id}`} className="rounded-[8px] bg-[var(--color-primary)] px-3 py-1.5 text-sm font-medium text-white">收到 Offer，录入</Link>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
