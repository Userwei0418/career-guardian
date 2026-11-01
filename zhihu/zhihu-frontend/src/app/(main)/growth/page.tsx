import KnowledgePreview from "@/components/knowledge/KnowledgePreview";
import GrowthInquiryPanel from "@/components/growth/GrowthInquiryPanel";

export default function GrowthPage() {
  return <div className="space-y-8 pb-12">
    <section className="overflow-hidden">
      <p className="text-sm font-semibold text-[var(--color-primary-dark)]">成长</p>
      <div className="mt-4 grid gap-7 lg:grid-cols-[1.15fr_0.85fr] lg:items-end">
        <div><h1 className="text-2xl font-bold leading-[34px]">成长记录</h1><p className="mt-2 max-w-3xl text-[var(--color-text-secondary)] text-sm">分三部分管理：当下的事、过去的果、未来的路。系统整理的内容需要你确认后才会保存。</p></div>
        <div className="rounded-[10px] bg-[var(--color-bg-warm)] p-5 text-sm leading-6 text-[var(--color-text-secondary)]"><p className="font-semibold text-[var(--color-text-primary)]">可信边界</p><p className="mt-2">工作原文默认不保存；能力只来自本人确认或证据确认；私人反思不进入导出；任何外部行动都不会自动发生。</p></div>
      </div>
    </section>
    <GrowthInquiryPanel />
    <section><KnowledgePreview categories={["入职阶段", "跳槽成长", "求职阶段"]} keywords={["工作", "成长", "STAR", "能力", "目标"]} fallbackToCategory limit={3} showAllLink title="与职场成长相关的知识" /></section>
  </div>;
}
