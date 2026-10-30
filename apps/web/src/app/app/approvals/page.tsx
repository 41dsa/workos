"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";

type Approval = {
  id: string;
  task_id: string;
  action_type: string;
  risk_level: string;
  reason: string;
  status: string;
  proposed_action: Record<string, unknown>;
  impact?: Record<string, unknown> | null;
};

export default function ApprovalsPage() {
  const { user, loading, refresh } = useAuthSession();
  const [items, setItems] = useState<Approval[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const load = useCallback(async () => {
    const data = await apiClient.get<Approval[]>("/approvals?status=pending");
    setItems(data);
  }, []);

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
  }, [user, load]);

  async function decide(id: string, action: "approve" | "reject") {
    setBusyId(id);
    try {
      await apiClient.post(`/approvals/${id}/${action}`, {
        comment: action === "approve" ? "同意执行" : "拒绝执行",
      });
      await load();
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
        <h1 className="text-2xl font-semibold">审批中心</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">审批中心</h1>
        <p className="mt-1 text-sm text-muted">展示动作、证据、影响与风险，支持批准 / 拒绝 / 接管。</p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      <div className="space-y-4">
        {items.map((item) => (
          <div key={item.id} className="border border-line bg-panel p-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <Link href={`/app/approvals/${item.id}`} className="font-semibold text-ink hover:underline">
                  {item.action_type}
                </Link>
                <div className="mt-1 text-sm text-muted">{item.reason}</div>
              </div>
              <div className="flex items-center gap-2">
                <StatusBadge status={item.risk_level} />
                <StatusBadge status={item.status} />
              </div>
            </div>
            <div className="mt-3 text-xs text-muted">
              任务：
              <Link href={`/app/tasks/${item.task_id}`} className="text-primary">
                {item.task_id}
              </Link>
            </div>
            <pre className="mt-3 overflow-auto bg-surface p-3 text-xs text-muted">
              {JSON.stringify(
                { proposed_action: item.proposed_action, impact: item.impact },
                null,
                2,
              )}
            </pre>
            <div className="mt-4 flex gap-2">
              <button
                type="button"
                disabled={busyId === item.id}
                onClick={() => void decide(item.id, "approve")}
                className="bg-primary px-3 py-1.5 text-sm text-white disabled:opacity-60"
              >
                批准
              </button>
              <button
                type="button"
                disabled={busyId === item.id}
                onClick={() => void decide(item.id, "reject")}
                className="border border-line px-3 py-1.5 text-sm disabled:opacity-60"
              >
                拒绝
              </button>
              <Link href={`/app/approvals/${item.id}`} className="border border-line px-3 py-1.5 text-sm">
                详情
              </Link>
            </div>
          </div>
        ))}
        {!items.length ? <p className="text-sm text-muted">当前没有待审批事项</p> : null}
      </div>
    </div>
  );
}
