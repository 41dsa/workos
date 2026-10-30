"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { Agent, Task, Trace } from "@/lib/api/types-domain";

const TABS = [
  "Overview",
  "Performance",
  "Skills",
  "Tools",
  "Knowledge",
  "Tasks",
  "Trace",
  "Version",
] as const;

export default function AgentDetailPage() {
  const params = useParams<{ id: string }>();
  const { user, loading, refresh } = useAuthSession();
  const [agent, setAgent] = useState<Agent | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [traces, setTraces] = useState<Trace[]>([]);
  const [tab, setTab] = useState<(typeof TABS)[number]>("Overview");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    Promise.all([
      apiClient.get<Agent>(`/agents/${params.id}`),
      apiClient.get<Task[]>("/tasks"),
      apiClient.get<Trace[]>("/observability/traces?limit=50"),
    ])
      .then(([agentData, taskData, traceData]) => {
        if (cancelled) return;
        setAgent(agentData);
        setTasks(taskData.filter((task) => task.agent_id === agentData.id));
        setTraces(
          traceData.filter((trace) =>
            taskData.some((task) => task.agent_id === agentData.id && task.id === trace.root_id),
          ),
        );
        setError(null);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user, params.id]);

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) return <LoginPanel onSuccess={() => void refresh()} />;
  if (!agent && !error) return <p className="text-sm text-muted">加载 Agent…</p>;

  const success = tasks.filter((task) => task.status === "COMPLETED").length;
  const rate = tasks.length ? Math.round((success / tasks.length) * 100) : 0;

  return (
    <div className="space-y-6">
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {agent ? (
        <>
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <Link href="/app/agents" className="text-sm text-primary">
                ← AI 员工
              </Link>
              <h1 className="mt-2 text-2xl font-semibold text-ink">{agent.name}</h1>
              <p className="mt-1 text-sm text-muted">{agent.goal}</p>
            </div>
            <StatusBadge status={agent.status} />
          </div>

          <div className="flex flex-wrap gap-2">
            {TABS.map((item) => (
              <button
                key={item}
                type="button"
                className={`border px-3 py-1.5 text-sm ${
                  tab === item ? "border-ink bg-ink text-white" : "border-line bg-panel"
                }`}
                onClick={() => setTab(item)}
              >
                {item}
              </button>
            ))}
          </div>

          <div className="border border-line bg-panel p-4 text-sm">
            {tab === "Overview" ? (
              <div className="grid gap-3 md:grid-cols-2">
                <div>角色：{agent.role || "—"}</div>
                <div>风险：{agent.risk_level}</div>
                <div>Runtime：{agent.runtime_id || "未绑定"}</div>
                <div>版本：v{agent.current_version ?? 1}</div>
                <div>Skills：{agent.skill_ids.length}</div>
                <div>Tools：{agent.tool_ids.length}</div>
                <div>Knowledge：{agent.knowledge_space_ids?.length ?? 0}</div>
                <div>描述：{agent.description || "无"}</div>
              </div>
            ) : null}
            {tab === "Performance" ? (
              <div className="grid gap-3 md:grid-cols-3">
                <div>任务数 {tasks.length}</div>
                <div>完成 {success}</div>
                <div>成功率 {rate}%</div>
              </div>
            ) : null}
            {tab === "Skills" ? (
              <pre className="overflow-auto text-xs">{JSON.stringify(agent.skill_ids, null, 2)}</pre>
            ) : null}
            {tab === "Tools" ? (
              <pre className="overflow-auto text-xs">{JSON.stringify(agent.tool_ids, null, 2)}</pre>
            ) : null}
            {tab === "Knowledge" ? (
              <pre className="overflow-auto text-xs">
                {JSON.stringify(agent.knowledge_space_ids || [], null, 2)}
              </pre>
            ) : null}
            {tab === "Tasks" ? (
              <div className="space-y-2">
                {tasks.map((task) => (
                  <Link key={task.id} href={`/app/tasks/${task.id}`} className="block border border-line p-3">
                    <div className="flex items-center justify-between gap-3">
                      <span>{task.title}</span>
                      <StatusBadge status={task.status} />
                    </div>
                  </Link>
                ))}
              </div>
            ) : null}
            {tab === "Trace" ? (
              <div className="space-y-2">
                {traces.map((trace) => (
                  <Link
                    key={trace.id}
                    href="/app/observability"
                    className="block border border-line p-3"
                  >
                    {trace.name} · tok {trace.total_tokens} · ${trace.total_cost}
                  </Link>
                ))}
                {!traces.length ? <p className="text-muted">暂无 Trace</p> : null}
              </div>
            ) : null}
            {tab === "Version" ? (
              <pre className="overflow-auto text-xs">{JSON.stringify(agent.versions || [], null, 2)}</pre>
            ) : null}
          </div>
        </>
      ) : null}
    </div>
  );
}
