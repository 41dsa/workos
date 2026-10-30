"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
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
  comment?: string | null;
};

export default function ApprovalDetailPage() {
  const params = useParams<{ id: string }>();
  const { user, loading, refresh } = useAuthSession();
  const [item, setItem] = useState<Approval | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const data = await apiClient.get<Approval>(`/approvals/${params.id}`);
    setItem(data);
  }, [params.id]);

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

  async function decide(action: "approve" | "reject") {
    setBusy(true);
    try {
      await apiClient.post(`/approvals/${params.id}/${action}`, {
        comment: action === "approve" ? "同意执行" : "拒绝执行",
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "操作失败");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) return <LoginPanel onSuccess={() => void refresh()} />;
  if (!item && !error) return <p className="text-sm text-muted">加载审批…</p>;

  return (
    <div className="space-y-6">
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {item ? (
        <>
          <div>
            <Link href="/app/approvals" className="text-sm text-primary">
              ← 审批中心
            </Link>
            <div className="mt-2 flex flex-wrap items-start justify-between gap-3">
              <div>
                <h1 className="text-2xl font-semibold text-ink">{item.action_type}</h1>
                <p className="mt-1 text-sm text-muted">{item.reason}</p>
              </div>
              <div className="flex gap-2">
                <StatusBadge status={item.risk_level} />
                <StatusBadge status={item.status} />
              </div>
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <Card title="为什么要做" body={item.reason} />
            <Card
              title="AI 准备做什么"
              body={JSON.stringify(item.proposed_action, null, 2)}
              pre
            />
            <Card title="影响什么" body={JSON.stringify(item.impact || {}, null, 2)} pre />
            <Card
              title="风险与后果"
              body={`风险等级 ${item.risk_level}。批准后将继续执行外部动作；拒绝则任务终止。`}
            />
          </div>

          <div className="text-sm text-muted">
            关联任务：
            <Link href={`/app/tasks/${item.task_id}`} className="text-primary">
              {item.task_id}
            </Link>
          </div>

          {item.status === "pending" ? (
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={busy}
                onClick={() => void decide("approve")}
                className="bg-primary px-4 py-2 text-sm text-white disabled:opacity-60"
              >
                Approve
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => void decide("reject")}
                className="border border-line px-4 py-2 text-sm disabled:opacity-60"
              >
                Reject
              </button>
              <Link href={`/app/tasks/${item.task_id}`} className="border border-line px-4 py-2 text-sm">
                Take Over
              </Link>
            </div>
          ) : (
            <p className="text-sm text-muted">已决策：{item.comment || item.status}</p>
          )}
        </>
      ) : null}
    </div>
  );
}

function Card({ title, body, pre = false }: { title: string; body: string; pre?: boolean }) {
  return (
    <div className="border border-line bg-panel p-4">
      <h2 className="font-medium">{title}</h2>
      {pre ? (
        <pre className="mt-2 overflow-auto text-xs text-muted">{body}</pre>
      ) : (
        <p className="mt-2 text-sm text-muted">{body}</p>
      )}
    </div>
  );
}
