"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { Integration } from "@/lib/api/types-domain";

export default function IntegrationsPage() {
  const { user, loading, refresh } = useAuthSession();
  const [items, setItems] = useState<Integration[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  async function load() {
    const data = await apiClient.get<Integration[]>("/integrations");
    setItems(data);
  }

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    load()
      .then(() => {
        if (!cancelled) setError(null);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  async function runAction(id: string, action: "test" | "sync" | "disconnect") {
    setBusyId(id);
    try {
      const result = await apiClient.post<Record<string, unknown>>(`/integrations/${id}/${action}`);
      setMessage(
        action === "sync"
          ? `同步完成：upserted=${String(result.upserted ?? "")}`
          : action === "test"
            ? `健康检查：${String(result.message ?? result.healthy)}`
            : "已断开",
      );
      await load();
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "操作失败");
    } finally {
      setBusyId(null);
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">企业连接</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">企业连接</h1>
        <p className="mt-1 text-sm text-muted">
          Integration → Adapter（Mock ERP/CRM/OA）→ Business Object，禁止业务直连外部系统。
        </p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {message ? <p className="text-sm text-muted">{message}</p> : null}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {items.map((item) => (
          <div key={item.id} className="border border-line bg-panel p-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="font-semibold text-ink">{item.name}</div>
                <div className="mt-1 text-xs text-muted">
                  {item.type} · {item.provider}
                </div>
              </div>
              <StatusBadge status={item.status} />
            </div>
            <p className="mt-3 text-xs text-muted">
              最近同步：{item.last_sync_at ? new Date(item.last_sync_at).toLocaleString() : "未同步"}
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              <button
                type="button"
                className="border border-line px-3 py-1.5 text-xs"
                disabled={busyId === item.id}
                onClick={() => void runAction(item.id, "test")}
              >
                测试
              </button>
              <button
                type="button"
                className="border border-line bg-ink px-3 py-1.5 text-xs text-white"
                disabled={busyId === item.id}
                onClick={() => void runAction(item.id, "sync")}
              >
                同步
              </button>
              <button
                type="button"
                className="border border-line px-3 py-1.5 text-xs"
                disabled={busyId === item.id}
                onClick={() => void runAction(item.id, "disconnect")}
              >
                断开
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
