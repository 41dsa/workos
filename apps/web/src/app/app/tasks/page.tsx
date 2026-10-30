"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge, formatStatusLabel } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { Task } from "@/lib/api/types-domain";

export default function TasksPage() {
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

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">我的任务</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">我的任务</h1>
        <p className="mt-1 text-sm text-muted">已接入 Stage 4 Task Engine。</p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      <div className="overflow-hidden border border-line bg-panel">
        <table className="w-full text-left text-sm">
          <thead className="bg-surface text-xs text-muted">
            <tr>
              <th className="px-4 py-3 font-medium">任务</th>
              <th className="px-4 py-3 font-medium">状态</th>
              <th className="px-4 py-3 font-medium">风险</th>
              <th className="px-4 py-3 font-medium">当前步骤</th>
            </tr>
          </thead>
          <tbody>
            {tasks.map((task) => (
              <tr key={task.id} className="border-t border-line">
                <td className="px-4 py-3">
                  <Link href={`/app/tasks/${task.id}`} className="font-medium text-ink hover:text-primary">
                    {task.title}
                  </Link>
                </td>
                <td className="px-4 py-3">
                  <StatusBadge status={task.status} />
                </td>
                <td className="px-4 py-3 text-muted">{task.risk_level ?? "—"}</td>
                <td className="px-4 py-3 text-muted">
                  {formatStatusLabel(task.current_step ?? "—")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
