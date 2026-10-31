"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { ApiHealthBadge } from "@/components/common/api-health-badge";
import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge, formatStatusLabel } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { ObservabilityMetrics, Task } from "@/lib/api/types-domain";
import { formatApprovalActionTitle } from "@/lib/execution/approval-summary";

type Approval = {
  id: string;
  task_id: string;
  action_type: string;
  risk_level: string;
  status: string;
  proposed_action?: Record<string, unknown> | null;
};

export default function WorkspacePage() {
  const { user, loading, refresh } = useAuthSession();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [metrics, setMetrics] = useState<ObservabilityMetrics | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    Promise.all([
      apiClient.get<Task[]>("/tasks"),
      apiClient.get<Approval[]>("/approvals?status=pending"),
      apiClient.get<ObservabilityMetrics>("/observability/metrics"),
    ])
      .then(([taskData, approvalData, metricsData]) => {
        if (cancelled) return;
        setTasks(taskData);
        setApprovals(approvalData);
        setMetrics(metricsData);
        setError(null);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold text-ink">工作台</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  const completed = tasks.filter((task) => task.status === "COMPLETED");
  const waiting = tasks.filter((task) => task.status === "WAITING_APPROVAL");
  const running = tasks.filter((task) => task.status === "RUNNING");
  return (
    <div className="space-y-6">
      <section className="border border-line bg-panel p-6">
        <div className="text-sm text-muted">Enterprise AI WorkOS</div>
        <h1 className="mt-2 text-3xl font-semibold text-ink">你好，{user.display_name}</h1>
        <p className="mt-2 max-w-2xl text-sm text-muted">
          通过 Copilot 或 AI 员工发起客服、知识、数据、研究、内容、会议等任务；执行链含审批与 Trace。
        </p>
        <div className="mt-4 flex flex-wrap gap-3">
          <Link href="/app/copilot" className="border border-ink bg-ink px-4 py-2 text-sm text-white">
            打开 AI Copilot
          </Link>
          <Link href="/app/agents" className="border border-line px-4 py-2 text-sm">
            AI 员工
          </Link>
          <Link href="/app/tasks" className="border border-line px-4 py-2 text-sm">
            我的任务
          </Link>
        </div>
      </section>

      <div className="grid gap-4 md:grid-cols-4">
        {[
          { label: "AI 完成", value: String(completed.length) },
          { label: "待审批", value: String(waiting.length || approvals.length) },
          { label: "执行中", value: String(running.length) },
          {
            label: "节省人工（估）",
            value: `${Math.max(completed.length * 12, metrics?.tool_call_count ?? 0)} min`,
          },
        ].map((metric) => (
          <div key={metric.label} className="border border-line bg-panel p-4">
            <div className="text-xs text-muted">{metric.label}</div>
            <div className="mt-2 text-2xl font-semibold">{metric.value}</div>
          </div>
        ))}
      </div>

      {error ? <p className="text-sm text-danger">{error}</p> : null}

      <div className="grid gap-4 xl:grid-cols-2">
        <WorkList
          title="执行中任务"
          href="/app/tasks"
          items={running.slice(0, 6).map((task) => ({
            id: task.id,
            title: task.title,
            meta: formatStatusLabel(task.current_step ?? "running"),
            status: task.status,
            href: `/app/tasks/${task.id}`,
          }))}
        />
        <WorkList
          title="待审批"
          href="/app/approvals"
          items={approvals.slice(0, 6).map((item) => ({
            id: item.id,
            title: formatApprovalActionTitle(item.action_type, item.proposed_action),
            meta: formatStatusLabel(item.risk_level),
            status: item.status === "pending" ? "WAITING_APPROVAL" : item.status,
            href: `/app/approvals/${item.id}`,
          }))}
        />
        <WorkList
          title="风险关注"
          href="/app/approvals"
          items={[
            ...waiting.slice(0, 3).map((task) => ({
              id: `task-${task.id}`,
              title: task.title,
              meta: formatStatusLabel(task.risk_level || "R3"),
              status: task.status,
              href: `/app/tasks/${task.id}`,
            })),
            ...approvals.slice(0, 3).map((item) => ({
              id: `approval-${item.id}`,
              title: formatApprovalActionTitle(item.action_type, item.proposed_action),
              meta: formatStatusLabel(item.risk_level),
              status: item.status === "pending" ? "WAITING_APPROVAL" : item.status,
              href: `/app/approvals/${item.id}`,
            })),
          ]}
        />
        <WorkList
          title="最近完成"
          href="/app/tasks"
          items={completed.slice(0, 6).map((task) => ({
            id: task.id,
            title: task.title,
            meta: task.completed_at ? new Date(task.completed_at).toLocaleString() : "completed",
            status: task.status,
            href: `/app/tasks/${task.id}`,
          }))}
        />
      </div>

      <ApiHealthBadge />
    </div>
  );
}

function WorkList({
  title,
  href,
  items,
}: {
  title: string;
  href: string;
  items: Array<{ id: string; title: string; meta: string; status: string; href: string }>;
}) {
  return (
    <div className="border border-line bg-panel p-4">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="font-medium">{title}</h2>
        <Link href={href} className="text-sm text-primary">
          查看全部
        </Link>
      </div>
      <div className="divide-y divide-line">
        {items.map((item) => (
          <Link
            key={item.id}
            href={item.href}
            className="flex items-center justify-between gap-3 py-3 text-sm hover:bg-surface"
          >
            <div>
              <div className="font-medium text-ink">{item.title}</div>
              <div className="text-xs text-muted">{item.meta}</div>
            </div>
            <StatusBadge status={item.status} />
          </Link>
        ))}
        {!items.length ? <p className="py-3 text-sm text-muted">暂无数据</p> : null}
      </div>
    </div>
  );
}
