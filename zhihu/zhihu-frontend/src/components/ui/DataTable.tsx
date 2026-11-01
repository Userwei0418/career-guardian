"use client";

import { useState, type ReactNode } from "react";

export type DataColumn<T> = {
  key: string;
  header: ReactNode;
  align?: "left" | "right";
  width?: string;
  numeric?: boolean;
  render: (row: T) => ReactNode;
};

type ServerPaging = { page: number; pageSize: number; total: number; onChange: (page: number, pageSize: number) => void };

const PAGE_SIZES = [10, 20, 50, 100];

function pageNumbers(current: number, count: number): (number | "…")[] {
  if (count <= 7) return Array.from({ length: count }, (_, i) => i + 1);
  const out: (number | "…")[] = [1];
  const start = Math.max(2, current - 1);
  const end = Math.min(count - 1, current + 1);
  if (start > 2) out.push("…");
  for (let i = start; i <= end; i++) out.push(i);
  if (end < count - 1) out.push("…");
  out.push(count);
  return out;
}

export function Pagination({ page, pageSize, total, onChange }: ServerPaging) {
  const count = Math.max(1, Math.ceil(total / pageSize));
  const [jump, setJump] = useState("");
  const go = (p: number) => onChange(Math.min(count, Math.max(1, p)), pageSize);
  const btn = "inline-flex h-7 min-w-7 items-center justify-center rounded-[6px] border px-2 text-[13px] disabled:cursor-not-allowed disabled:opacity-40";
  return (
    <div className="flex flex-wrap items-center gap-2 border-t border-[var(--color-border)] bg-[var(--color-bg-subtle)] px-3 py-2 text-[13px] text-[var(--color-text-secondary)]">
      <span>共 {total} 条</span>
      <label className="flex items-center gap-1">每页
        <select aria-label="每页条数" value={pageSize} onChange={(e) => onChange(1, Number(e.target.value))} className="h-7 rounded-[6px] border border-[var(--color-border-strong)] bg-white px-1">
          {PAGE_SIZES.map((n) => <option key={n} value={n}>{n}</option>)}
        </select>条
      </label>
      <div className="ml-auto flex items-center gap-1">
        <button type="button" className={`${btn} border-[var(--color-border-strong)] bg-white`} disabled={page <= 1} onClick={() => go(page - 1)}>上一页</button>
        {pageNumbers(page, count).map((n, i) => n === "…" ? <span key={`e${i}`} className="px-1">…</span> : (
          <button key={n} type="button" aria-current={n === page ? "page" : undefined} onClick={() => go(n)} className={`${btn} ${n === page ? "border-[var(--color-primary)] bg-[var(--color-primary)] text-white" : "border-[var(--color-border-strong)] bg-white"}`}>{n}</button>
        ))}
        <button type="button" className={`${btn} border-[var(--color-border-strong)] bg-white`} disabled={page >= count} onClick={() => go(page + 1)}>下一页</button>
        <form className="ml-2 flex items-center gap-1" onSubmit={(e) => { e.preventDefault(); const n = Number(jump); if (n) go(n); setJump(""); }}>
          <span>跳至</span>
          <input aria-label="跳转页码" inputMode="numeric" value={jump} onChange={(e) => setJump(e.target.value.replace(/\D/g, ""))} className="h-7 w-12 rounded-[6px] border border-[var(--color-border-strong)] bg-white px-1.5 text-center" />
          <span>页</span>
        </form>
      </div>
    </div>
  );
}

/**
 * 通用数据表：容器限高（一屏内），表体内部滚动，表头吸顶，分页条固定在容器底部。
 * 传 server 走服务端分页，否则对 rows 做客户端分页。
 */
export function DataTable<T>({ columns, rows, rowKey, onRowClick, rowClassName, server, maxHeight = "calc(100vh - 220px)", minWidth = 640, empty = "暂无数据", defaultPageSize = 20, loading = false }: {
  columns: DataColumn<T>[];
  rows: T[];
  rowKey: (row: T, index: number) => string | number;
  onRowClick?: (row: T) => void;
  rowClassName?: (row: T) => string;
  server?: ServerPaging;
  maxHeight?: string;
  minWidth?: number;
  empty?: ReactNode;
  defaultPageSize?: number;
  loading?: boolean;
}) {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(defaultPageSize);
  const total = server ? server.total : rows.length;
  const size = server ? server.pageSize : pageSize;
  const count = Math.max(1, Math.ceil(total / size));
  const current = server ? server.page : Math.min(page, count);
  const visible = server ? rows : rows.slice((current - 1) * size, current * size);
  const onChange = server ? server.onChange : (p: number, s: number) => { setPage(p); setPageSize(s); };

  return (
    <div className="flex flex-col overflow-hidden rounded-[10px] border border-[var(--color-border)] bg-white" style={{ maxHeight }}>
      <div className="min-h-0 flex-1 overflow-auto">
        <table className="w-full border-separate border-spacing-0 text-sm" style={{ minWidth }}>
          <thead>
            <tr>
              {columns.map((c) => (
                <th key={c.key} style={c.width ? { width: c.width } : undefined} className={`sticky top-0 z-[1] border-b border-[var(--color-border)] bg-[var(--color-bg-subtle)] px-4 py-2.5 text-xs font-normal text-[var(--color-text-muted)] ${c.align === "right" ? "text-right" : "text-left"}`}>{c.header}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={columns.length} className="px-4 py-6 text-center text-[var(--color-text-muted)]">正在读取…</td></tr>}
            {!loading && visible.length === 0 && <tr><td colSpan={columns.length} className="px-4 py-6 text-center text-[var(--color-text-muted)]">{empty}</td></tr>}
            {!loading && visible.map((row, i) => (
              <tr key={rowKey(row, i)} onClick={onRowClick ? () => onRowClick(row) : undefined} className={`${onRowClick ? "cursor-pointer hover:bg-[var(--color-bg-subtle)]" : ""} ${rowClassName?.(row) || ""}`}>
                {columns.map((c) => <td key={c.key} className={`border-b border-[var(--color-border-light)] px-4 py-2.5 align-top ${c.align === "right" ? "text-right" : "text-left"} ${c.numeric ? "font-num tabular-nums" : ""}`}>{c.render(row)}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Pagination page={current} pageSize={size} total={total} onChange={onChange} />
    </div>
  );
}

/** 适配已有 JSX 行的分页表：传入表头和行节点数组，提供限高滚动、吸顶表头、底部分页条。 */
export function PagedTable({ head, rows, className = "w-full text-sm", maxHeight = "calc(100vh - 240px)", defaultPageSize = 20, empty = "暂无数据" }: { head: ReactNode; rows: ReactNode[]; className?: string; maxHeight?: string; defaultPageSize?: number; empty?: ReactNode }) {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(defaultPageSize);
  const list = Array.isArray(rows) ? rows.filter(Boolean) : [];
  const count = Math.max(1, Math.ceil(list.length / pageSize));
  const current = Math.min(page, count);
  return (
    <div className="flex flex-col overflow-hidden rounded-[10px] border border-[var(--color-border)] bg-white" style={{ maxHeight }}>
      <div className="paged-table min-h-0 flex-1 overflow-auto">
        <table className={className}>
          <thead>{head}</thead>
          <tbody>{list.length ? list.slice((current - 1) * pageSize, current * pageSize) : <tr><td colSpan={99} className="px-4 py-6 text-center text-[var(--color-text-muted)]">{empty}</td></tr>}</tbody>
        </table>
      </div>
      <Pagination page={current} pageSize={pageSize} total={list.length} onChange={(p, s) => { setPage(p); setPageSize(s); }} />
    </div>
  );
}
