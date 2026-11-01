"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import JobTargets from "@/components/profile/JobTargets";
import { api } from "@/lib/api";

interface PrepResume {
  id: number;
  version_number: number;
  display_name: string;
  extracted_skills: string[];
  profile_parse_mode: string;
  profile_summary: string;
  is_active: boolean;
  text_length: number;
  created_at: string;
}

/** 机会页内的“我的准备”：当前简历 → 目标岗位 → 能力路线 / 微调简历，一条链路不必跳到个人中心。 */
export default function OpportunityPrep({ onResumesChanged }: { onResumesChanged?: (resumes: PrepResume[]) => void }) {
  const [resumes, setResumes] = useState<PrepResume[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    const result = await api.get<PrepResume[]>("/resumes/");
    setResumes(result);
    setLoaded(true);
    onResumesChanged?.(result);
  }, [onResumesChanged]);

  useEffect(() => {
    void Promise.resolve().then(refresh).catch(() => setLoaded(true));
  }, [refresh]);

  const upload = async (file: File | null) => {
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", file);
      await api.upload("/resumes/upload", form);
      await refresh();
    } catch (uploadError) {
      setError(uploadError instanceof Error ? uploadError.message : "简历解析失败");
    } finally {
      setBusy(false);
    }
  };

  const active = resumes.find((item) => item.is_active) ?? null;

  return (
    <div className="space-y-6">
      <section className="rounded-[10px] border border-[var(--color-border-light)] bg-white p-6" aria-labelledby="prep-resume-title">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold text-[var(--color-primary-dark)]">第 1 步 · 简历</p>
            <h2 id="prep-resume-title" className="mt-1 text-base font-semibold">用于匹配的简历</h2>
            <p className="mt-2 max-w-[72ch] text-sm leading-6 text-[var(--color-text-secondary)]">上传后会自动解析学历、经历和技能；岗位列表的技能覆盖、详情页的证据匹配都使用当前简历。</p>
          </div>
          <label className={`btn-primary cursor-pointer ${busy ? "pointer-events-none opacity-60" : ""}`}>
            {busy ? "解析中..." : active ? "上传新版本" : "上传 PDF / Word / TXT"}
            <input type="file" accept=".pdf,.docx,.txt,.png,.jpg,.jpeg" className="hidden" disabled={busy} onChange={(event) => { void upload(event.target.files?.[0] ?? null); event.target.value = ""; }} />
          </label>
        </div>
        {error && <p className="mt-3 rounded-[8px] bg-[var(--color-bg-warm)] px-4 py-2 text-sm text-[var(--color-danger,#b42318)]">{error}</p>}
        {loaded && !active && <p className="mt-4 rounded-[10px] border border-dashed border-[var(--color-border)] bg-[var(--color-bg-warm)] px-4 py-5 text-sm text-[var(--color-text-secondary)]">还没有简历。先上传一份，再到“岗位”里挑选想核对的 JD。</p>}
        {active && (
          <div className="mt-4 rounded-[10px] bg-[var(--color-bg-subtle)] p-4">
            <p className="text-sm font-medium">v{active.version_number} · {active.display_name}<span className="ml-2 rounded-[6px] bg-[var(--color-primary-light)] px-2 py-0.5 text-xs text-[var(--color-primary-dark)]">当前使用</span></p>
            <p className="mt-1 text-xs text-[var(--color-text-muted)]">{active.text_length.toLocaleString("zh-CN")} 字 · {active.profile_parse_mode === "ai" ? "AI 已解析" : "规则解析"} · 共 {resumes.length} 个版本</p>
            {active.profile_summary && <p className="mt-2 max-w-[72ch] text-sm leading-6 text-[var(--color-text-secondary)]">{active.profile_summary}</p>}
            {active.extracted_skills.length > 0 && <div className="mt-3 flex flex-wrap gap-2">{active.extracted_skills.slice(0, 16).map((skill) => <span key={skill} className="rounded-[6px] border border-[var(--color-border-light)] bg-white px-2 py-1 text-xs">{skill}</span>)}</div>}
            <Link href="/profile?section=resumes" className="mt-3 inline-block text-sm text-[var(--color-primary-dark)] hover:underline">管理全部版本 →</Link>
          </div>
        )}
      </section>

      <section aria-label="目标岗位与准备">
        <p className="mb-2 text-xs font-semibold text-[var(--color-primary-dark)]">第 2 步 · 目标岗位、能力路线与投递版简历</p>
        <JobTargets resumes={resumes} onResumeCreated={refresh} />
      </section>
    </div>
  );
}
