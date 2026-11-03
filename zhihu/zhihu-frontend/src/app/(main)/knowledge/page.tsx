"use client";

import { DataTable } from "@/components/ui";
import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import { useArticleDrawer } from "@/context/ArticleContext";

interface Article {
  slug: string;
  title: string;
  category: string;
  tags: string[];
  summary: string;
}

const categoryOrder = [
  "新手必知",
  "看懂薪资",
  "在校阶段",
  "求职阶段",
  "签约阶段",
  "入职阶段",
  "理财阶段",
  "跳槽成长",
];


export default function KnowledgePage() {
  const [articles, setArticles] = useState<Article[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [activeCategory, setActiveCategory] = useState<string | null>(null);
  const { openArticle } = useArticleDrawer();

  useEffect(() => {
    api.get<Article[]>("/knowledge/")
      .then(setArticles)
      .catch(() => setArticles([]))
      .finally(() => setLoading(false));
  }, []);

  // 搜索
  const [searchResults, setSearchResults] = useState<Article[] | null>(null);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    if (!searchQuery.trim()) return;
    const timer = setTimeout(() => {
      setSearching(true);
      api.get<Article[]>(`/knowledge/search?keyword=${encodeURIComponent(searchQuery)}`)
        .then((res) => {
          if (res && !Array.isArray(res)) {
            setSearchResults([res as Article]);
          } else {
            setSearchResults([]);
          }
        })
        .catch(() => setSearchResults([]))
        .finally(() => setSearching(false));
    }, 400);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  if (loading) {
    return <div className="text-center py-20 text-[var(--color-text-muted)]">加载中...</div>;
  }

  // 按分类分组
  const grouped: Record<string, Article[]> = {};
  const effectiveSearchResults = searchQuery.trim() ? searchResults : null;
  const displayArticles = effectiveSearchResults !== null ? effectiveSearchResults : articles;

  for (const a of displayArticles) {
    if (activeCategory && a.category !== activeCategory) continue;
    if (!grouped[a.category]) grouped[a.category] = [];
    grouped[a.category].push(a);
  }

  const sortedCategories = Object.keys(grouped).sort(
    (a, b) => (categoryOrder.indexOf(a) === -1 ? 99 : categoryOrder.indexOf(a)) - (categoryOrder.indexOf(b) === -1 ? 99 : categoryOrder.indexOf(b))
  );

  const allCategories = [...new Set(articles.map((a) => a.category))].sort(
    (a, b) => (categoryOrder.indexOf(a) === -1 ? 99 : categoryOrder.indexOf(a)) - (categoryOrder.indexOf(b) === -1 ? 99 : categoryOrder.indexOf(b))
  );

  return (
    <div className="space-y-8">
      {/* 头部 */}
      <div>
        <h1 className="text-2xl font-bold mb-2 leading-[34px]">知识库</h1>
        <p className="text-[var(--color-text-secondary)] text-sm">
          试用期、社保公积金、合同、个税等常见问题的说明文章。
        </p>
      </div>

      {/* 搜索 */}
      <div>
        <div className="flex gap-3">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => { setSearchQuery(e.target.value); }}
            placeholder="搜索你想知道的，比如：试用期、公积金"
            className="flex-1 h-9 px-3 rounded-[8px] border border-[var(--color-border-strong)] bg-white text-sm focus:outline-none focus:border-[var(--color-primary)] transition-colors"
          />
          {searching && (
            <span className="flex items-center text-sm text-[var(--color-text-muted)]">搜索中...</span>
          )}
        </div>
      </div>

      {/* 分类筛选 */}
      <div className="flex flex-wrap gap-2">
        <button
          onClick={() => { setActiveCategory(null); }}
          className={`px-3 py-1.5 rounded-[6px] text-sm transition-colors ${
            !activeCategory
              ? "bg-[var(--color-primary)] text-white"
              : "bg-[var(--color-bg-warm)] text-[var(--color-text-secondary)] hover:bg-[var(--color-primary-light)]"
          }`}
        >
          全部 ({articles.length})
        </button>
        {allCategories.map((cat) => (
          <button
            key={cat}
            onClick={() => { setActiveCategory(activeCategory === cat ? null : cat); }}
            className={`px-3 py-1.5 rounded-[6px] text-sm transition-colors ${
              activeCategory === cat
                ? "bg-[var(--color-primary)] text-white"
                : "bg-[var(--color-bg-warm)] text-[var(--color-text-secondary)] hover:bg-[var(--color-primary-light)]"
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      {/* 搜索结果 */}
      {effectiveSearchResults !== null && (
        <div>
          <p className="text-sm text-[var(--color-text-muted)] mb-4">
            {effectiveSearchResults.length === 0 ? "没有找到相关文章" : `找到 ${effectiveSearchResults.length} 篇相关文章`}
          </p>
        </div>
      )}

      {/* 文章列表：统一 DataTable */}
      {sortedCategories.length > 0 && (
        <DataTable
          rows={sortedCategories.flatMap((category) => grouped[category].map((article) => ({ article, category })))}
          rowKey={(row) => row.article.slug}
          onRowClick={(row) => openArticle(row.article.slug)}
          defaultPageSize={20}
          maxHeight="calc(100vh - 400px)"
          minWidth={560}
          columns={[
            { key: "title", header: "文章", render: (row) => <span className="block min-w-0"><span className="block truncate font-medium">{row.article.title}</span><span className="mt-0.5 block truncate text-xs text-[var(--color-text-muted)]">{row.article.summary}</span></span> },
            { key: "cat", header: "分类", width: "120px", render: (row) => <span className="text-xs text-[var(--color-text-secondary)]">{row.category}</span> },
          ]}
        />
      )}

      {/* 空状态 */}
      {sortedCategories.length === 0 && !loading && (
        <div className="text-center py-16 text-[var(--color-text-muted)]">
          <p className="text-[28px] mb-4"></p>
          <p>没有找到匹配的文章</p>
        </div>
      )}
    </div>
  );
}
