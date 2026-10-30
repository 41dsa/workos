"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { ApiHealthBadge } from "@/components/common/api-health-badge";
import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { Task } from "@/lib/api/types-domain";

export default function WorkspacePage() {
  const { user, loading, refresh } = useAuthSession();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    apiClient
      .get<Task[]>("/tasks")
      .then((data) => {
        if (!cancelled) {
          setTasks(data);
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

  if (loading) {
    return <p className="text-sm text-muted">加载中…</p>;
  }

  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold text-ink">工作台</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  const completed = tasks.filter((task) => task.status === "COMPLETED").length;
  const waiting = tasks.filter((task) => task.status === "WAITING_APPROVAL").length;
  const running = tasks.filter((task) => task.status === "RUNNING").length;
  const recent = tasks.slice(0, 8);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">工作台</h1>
        <p className="mt-1 text-sm text-muted">
          你好，{user.display_name}。已接入 Task / Agent 后端数据（Stage 2–4）。
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-4">
        {[
          { label: "AI 完成", value: String(completed) },
          { label: "待审批", value: String(waiting) },
          { label: "执行中", value: String(running) },
          { label: "任务总数", value: String(tasks.length) },
        ].map((metric) => (
          <div key={metric.label} className="border border-line bg-panel p-4">
            <div className="text-xs text-muted">{metric.label}</div>
            <div className="mt-2 text-2xl font-semibold">{metric.value}</div>
          </div>
        ))}
      </div>

      <div className="border border-line bg-panel p-4">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-medium">最近任务</h2>
          <Link href="/app/tasks" className="text-sm text-primary">
            查看全部
          </Link>
        </div>
        {error ? <p className="text-sm text-danger">{error}</p> : null}
        <div className="divide-y divide-line">
          {recent.map((task) => (
            <Link
              key={task.id}
              href={`/app/tasks/${task.id}`}
              className="flex items-center justify-between gap-3 py-3 text-sm hover:bg-surface"
            >
              <div>
                <div className="font-medium text-ink">{task.title}</div>
                <div className="text-xs text-muted">{task.current_step ?? "—"}</div>
              </div>
              <StatusBadge status={task.status} />
            </Link>
          ))}
          {!recent.length && !error ? (
            <p className="py-3 text-sm text-muted">暂无任务</p>
          ) : null}
        </div>
      </div>

      <ApiHealthBadge />
    </div>
  );
}
