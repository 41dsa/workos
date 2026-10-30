"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { Task } from "@/lib/api/types-domain";

type TimelineEvent = {
  kind: string;
  title?: string;
  status?: string;
  tool_code?: string;
  step_id?: string;
};

type Approval = {
  id: string;
  task_id: string;
  status: string;
  action_type: string;
  reason: string;
};

export default function TaskDetailPage() {
  const params = useParams<{ id: string }>();
  const taskId = params.id;
  const { user, loading, refresh } = useAuthSession();
  const [task, setTask] = useState<Task | null>(null);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [approval, setApproval] = useState<Approval | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const [taskData, timelineData, approvals] = await Promise.all([
      apiClient.get<Task>(`/tasks/${taskId}`),
      apiClient.get<TimelineEvent[]>(`/tasks/${taskId}/timeline`),
      apiClient.get<Approval[]>("/approvals?status=pending"),
    ]);
    setTask(taskData);
    setTimeline(timelineData);
    setApproval(approvals.find((item) => item.task_id === taskId) ?? null);
  }, [taskId]);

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

  async function approve() {
    if (!approval) return;
    setBusy(true);
    try {
      await apiClient.post(`/approvals/${approval.id}/approve`, { comment: "同意发送" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "操作失败");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) return <LoginPanel onSuccess={() => void refresh()} />;
  if (!task && !error) return <p className="text-sm text-muted">加载任务…</p>;

  return (
    <div className="space-y-6">
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {task ? (
        <>
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h1 className="text-2xl font-semibold text-ink">{task.title}</h1>
              <p className="mt-1 text-sm text-muted">{task.description ?? "无描述"}</p>
            </div>
            <StatusBadge status={task.status} />
          </div>

          {task.status === "WAITING_APPROVAL" && approval ? (
            <div className="border border-line bg-panel p-4">
              <div className="font-medium">待审批：{approval.action_type}</div>
              <p className="mt-1 text-sm text-muted">{approval.reason}</p>
              <div className="mt-3 flex gap-2">
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void approve()}
                  className="rounded bg-primary px-4 py-2 text-sm text-white disabled:opacity-60"
                >
                  {busy ? "提交中…" : "批准并继续执行"}
                </button>
                <Link href="/app/approvals" className="rounded border border-line px-4 py-2 text-sm">
                  打开审批中心
                </Link>
              </div>
            </div>
          ) : null}

          <div className="border border-line bg-panel p-4">
            <h2 className="mb-3 font-medium">执行 Timeline</h2>
            <div className="space-y-3">
              {timeline.map((event, index) => (
                <div key={`${event.kind}-${event.step_id ?? index}`} className="border-l-2 border-line pl-3 text-sm">
                  <div className="font-medium">
                    {event.kind === "tool_call"
                      ? `Tool · ${event.tool_code}`
                      : event.title ?? event.step_id}
                  </div>
                  <div className="text-xs text-muted">{event.status ?? "—"}</div>
                </div>
              ))}
              {!timeline.length ? <p className="text-sm text-muted">暂无执行事件</p> : null}
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
