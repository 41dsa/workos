"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { KnowledgeSpace, SearchHit } from "@/lib/api/types-domain";

export default function KnowledgePage() {
  const { user, loading, refresh } = useAuthSession();
  const [spaces, setSpaces] = useState<KnowledgeSpace[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [query, setQuery] = useState("X100 售后政策");
  const [hits, setHits] = useState<SearchHit[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    apiClient
      .get<KnowledgeSpace[]>("/knowledge")
      .then((data) => {
        if (!cancelled) {
          setSpaces(data);
          setSelectedId(data[0]?.id ?? null);
          setError(null);
        }
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  async function runSearch() {
    if (!selectedId) return;
    setBusy(true);
    try {
      const data = await apiClient.post<SearchHit[]>(`/knowledge/${selectedId}/search`, {
        query,
        limit: 5,
        mode: "hybrid",
      });
      setHits(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "检索失败");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">企业知识</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">企业知识</h1>
        <p className="mt-1 text-sm text-muted">
          Knowledge Spaces + Hybrid Retrieval；Context Fabric 按 User ∩ Agent 权限过滤。
        </p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {spaces.map((space) => (
          <button
            key={space.id}
            type="button"
            className={`border p-4 text-left ${
              selectedId === space.id ? "border-ink bg-panel" : "border-line bg-panel"
            }`}
            onClick={() => setSelectedId(space.id)}
          >
            <div className="flex items-start justify-between gap-3">
              <div className="font-semibold text-ink">{space.name}</div>
              <StatusBadge status={space.visibility} />
            </div>
            <p className="mt-2 text-sm text-muted">{space.description || "无描述"}</p>
            <div className="mt-3 text-xs text-muted">文档 {space.document_count}</div>
          </button>
        ))}
      </div>

      <div className="border border-line bg-panel p-4">
        <div className="flex flex-col gap-3 md:flex-row">
          <input
            className="flex-1 border border-line bg-white px-3 py-2 text-sm"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="输入检索问题，例如：X100 售后政策是什么？"
          />
          <button
            type="button"
            className="border border-line bg-ink px-4 py-2 text-sm text-white"
            disabled={busy || !selectedId}
            onClick={() => void runSearch()}
          >
            混合检索
          </button>
        </div>
        <div className="mt-4 space-y-3">
          {hits.map((hit) => (
            <div key={hit.chunk_id} className="border border-line p-3">
              <div className="flex flex-wrap gap-3 text-xs text-muted">
                <span>{hit.document_name}</span>
                <span>
                  {hit.method} · score {hit.score}
                </span>
              </div>
              <p className="mt-2 whitespace-pre-wrap text-sm text-ink">{hit.content}</p>
            </div>
          ))}
          {!hits.length ? <p className="text-sm text-muted">暂无检索结果，点击「混合检索」试跑 Demo。</p> : null}
        </div>
      </div>
    </div>
  );
}
