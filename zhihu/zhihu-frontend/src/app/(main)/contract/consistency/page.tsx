"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { useContractStore } from "@/stores/contract";
import { useRouteEntityId } from "@/hooks/useRouteEntityId";
import { DataTable } from "@/components/ui/DataTable";

interface Diff {
  field: string;
  offer_value: string;
  contract_value: string;
  status: string;
  suggestion: string;
  source?: string;
  clause_id?: string | null;
  evidence_quote?: string | null;
  confidence?: number;
}

interface ConsistencyResult {
  contract_id: number;
  offer_id: number;
  diffs: Diff[];
  consistent_count: number;
  issue_count: number;
  synced_finding_count: number;
  synced_action_count: number;
  review_mode: string;
  model_status: string;
  provider_name: string | null;
  model_name: string | null;
  prompt_version: string | null;
  redaction_version: string | null;
}

const statusConfig: Record<string, { label: string; tag: string; icon: string }> = {
  consistent: { label: "一致", tag: "tag-success", icon: "" },
  vague: { label: "表述不同", tag: "tag-warning", icon: "" },
  mismatch: { label: "存在差异", tag: "tag-danger", icon: "" },
  missing: { label: "合同中缺失", tag: "tag-warning", icon: "" },
  uncertain: { label: "暂时无法确认", tag: "tag-warning", icon: "?" },
};

export default function ConsistencyPage() {
  const router = useRouter();
  const { contractId: storedContractId } = useContractStore();
  const { id: contractId, ready: contractIdReady } = useRouteEntityId("contractId", storedContractId);
  const [result, setResult] = useState<ConsistencyResult | null>(null);
  const [loadedContractId, setLoadedContractId] = useState<number | null>(null);
  const [error, setError] = useState("");
  const loading = !contractIdReady || Boolean(contractId && loadedContractId !== contractId);

  useEffect(() => {
    if (!contractIdReady) return;
    if (!contractId) return;
    api.post<ConsistencyResult>(`/contracts/${contractId}/consistency`)
      .then((response) => {
        setResult(response);
        setError("");
      })
      .catch((reason) => setError(reason instanceof Error ? reason.message : "一致性检查结果加载失败"))
      .finally(() => setLoadedContractId(contractId));
  }, [contractId, contractIdReady]);

  if (loading) return (
    <div className="w-full space-y-4" aria-busy="true">
      <h1 className="text-2xl font-bold leading-[34px]">Offer 与合同一致性核对</h1>
      <p className="text-sm text-[var(--color-text-secondary)]">正在逐项比较合同条款与 Offer：首次核对需要调用模型，约 20–40 秒；同一份合同和 Offer 再次打开会直接显示上次结果。</p>
      <div className="space-y-2">{[0, 1, 2, 3].map((i) => <div key={i} className="h-12 animate-pulse rounded-[8px] bg-[var(--color-bg-warm)]" />)}</div>
    </div>
  );

  if (error || !result) {
    return (
      <div className="max-w-2xl mx-auto space-y-6">
        <div className="card text-center py-10">
          <p className="text-[var(--color-text-secondary)] mb-4">{error || "请先完成合同审查"}</p>
          <button onClick={() => router.push("/contract/new")} className="btn-primary">上传合同</button>
        </div>
      </div>
    );
  }

  const diffs = result.diffs;
  const issues = diffs.filter(d => d.status !== "consistent");

  return (
    <div className="w-full space-y-4 pb-6">
      <header className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <h1 className="text-2xl font-bold leading-[34px]">Offer 与合同一致性核对</h1>
          <p className="mt-1 text-sm text-[var(--color-text-secondary)]">逐项比较合同条款与 Offer 记录，找不到原文依据的标为缺失或待确认。{result.review_mode === "ai_assisted_with_rules" ? `模型语义核对（${result.provider_name || "已配置服务"} · ${result.model_name || "模型"}）+ 本地规则兜底` : "本地规则核对"}；不发送合同原件或完整正文。</p>
        </div>
        <div className="flex shrink-0 items-center gap-3 text-sm">
          <span className="rounded-[8px] bg-[var(--color-danger-light)] px-3 py-1.5 text-[var(--color-danger)]"><strong>{issues.length}</strong> 需要关注</span>
          <span className="rounded-[8px] bg-[var(--color-primary-soft)] px-3 py-1.5 text-[var(--color-primary-dark)]"><strong>{result.consistent_count}</strong> 原文一致</span>
        </div>
      </header>

      {result.model_status !== "success" && <p className="rounded-[10px] bg-[var(--color-bg-warm)] px-4 py-3 text-sm text-[var(--color-primary-dark)]">这次模型语义核对没有完成，下面展示的是本地规则结果。</p>}
      {(result.synced_finding_count > 0 || result.synced_action_count > 0) && <p className="rounded-[10px] bg-[var(--color-primary-light)] px-4 py-2 text-xs text-[var(--color-primary-dark)]">差异已同步到权益：新增 {result.synced_finding_count} 条结论、{result.synced_action_count} 个待确认行动。</p>}

      <DataTable
        rows={diffs}
        rowKey={(d, i) => `${d.field}-${i}`}
        minWidth={900}
        maxHeight="calc(100vh - 300px)"
        columns={[
          { key: "field", header: "项目", width: "110px", render: (d) => <span><span className="font-medium">{d.field}</span><span className="block text-xs text-[var(--color-text-muted)]">{d.source === "ai_model" ? "模型核对" : "本地规则"}</span></span> },
          { key: "status", header: "结果", width: "100px", render: (d) => { const c = statusConfig[d.status] || statusConfig.mismatch; return <span className={`tag ${c.tag}`}>{c.icon} {c.label}</span>; } },
          { key: "offer", header: "Offer", width: "160px", render: (d) => <span>{d.offer_value}</span> },
          { key: "contract", header: "合同", width: "220px", render: (d) => <span title={d.evidence_quote ? `合同依据：${d.evidence_quote}` : undefined}>{d.contract_value}</span> },
          { key: "suggestion", header: "说明与下一步", render: (d) => <span className="text-[var(--color-primary-dark)]">{d.suggestion}</span> },
        ]}
      />

      <div className="flex gap-3">
        <button onClick={() => router.push(`/checklist?contractId=${contractId}`)} className="btn-primary">生成签约前清单</button>
        <button onClick={() => router.push(`/contract/review?contractId=${contractId}`)} className="btn-secondary">← 返回合同审查</button>
      </div>
    </div>
  );
}
