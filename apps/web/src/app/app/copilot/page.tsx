"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge, formatStatusLabel } from "@/components/common/status-badge";
import { ExecutionTimeline } from "@/components/execution/timeline";
import { useAuthSession } from "@/hooks/use-auth-session";
import { useTaskEvents } from "@/hooks/use-task-events";
import { apiClient } from "@/lib/api/client";
import type { Agent, Task } from "@/lib/api/types-domain";
import { formatAgentName, formatBusinessObjectType } from "@/lib/i18n/labels";

type ContextBuild = {
  knowledge: Array<{ space_name: string; hits: Array<{ content: string; score: number }> }>;
  business_objects: Array<{ object_type: string; name?: string | null; source_id?: string | null }>;
  filtered_out: string[];
};

const PRESETS = [
  "处理 ACME 500台 X100 询盘",
  "X100 售后政策是什么？",
  "Supplier A 延期，帮我评估供应链风险",
];

export default function CopilotPage() {
  const { user, loading, refresh } = useAuthSession();
  const [agents, setAgents] = useState<Agent[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [prompt, setPrompt] = useState(PRESETS[0]);
  const [agentId, setAgentId] = useState<string>("");
  const [activeTaskId, setActiveTaskId] = useState<string | null>(null);
  const [context, setContext] = useState<ContextBuild | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const { timeline, status, connected, setTimeline, setStatus } = useTaskEvents(activeTaskId, Boolean(activeTaskId));

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    Promise.all([apiClient.get<Agent[]>("/agents"), apiClient.get<Task[]>("/tasks")])
      .then(([agentData, taskData]) => {
        if (cancelled) return;
        setAgents(agentData);
        setTasks(taskData);
        const sales = agentData.find((item) => item.code === "sales-agent");
        setAgentId(sales?.id ?? agentData[0]?.id ?? "");
        setError(null);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  const conversations = useMemo(() => tasks.slice(0, 12), [tasks]);
  const activeTask = tasks.find((task) => task.id === activeTaskId) ?? null;

  async function runPrompt() {
    if (!agentId || !prompt.trim()) return;
    setBusy(true);
    try {
      const selected = agents.find((item) => item.id === agentId);
      const isKnowledge = /售后政策|知识库|是什么/.test(prompt);
      const isCs = /投诉|客诉|滞留|运单|工单|CUS\d+|SO20/.test(prompt);
      const isData = /统计|销售额|订单量|数据分析|汇总/.test(prompt);
      const isResearch = /竞品|市场研究|调研|对比.*市场|web.?search/i.test(prompt);
      const isContent = /文案|种草|公众号|小红书|内容运营|写一篇/.test(prompt);
      const isMeeting = /会议|纪要|周会|行动项|待办/.test(prompt);
      const resolvedAgent =
        agents.find((item) =>
          isCs
            ? item.code === "customer-service-agent"
            : isMeeting
              ? item.code === "meeting-agent"
              : isContent
                ? item.code === "content-agent"
                : isKnowledge
                  ? item.code === "knowledge-agent"
                  : isResearch
                    ? item.code === "research-agent"
                    : isData
                      ? item.code === "data-agent"
                      : item.code === selected?.code,
        ) ?? selected;

      const contextData = await apiClient.post<ContextBuild>("/context/build", {
        query: prompt,
        agent_id: resolvedAgent?.id,
      });
      setContext(contextData);

      const task = await apiClient.post<Task>("/tasks", {
        title: prompt.slice(0, 120),
        description: "由 Copilot 发起",
        agent_id: resolvedAgent?.id,
        risk_level: resolvedAgent?.risk_level ?? "R2",
        input: {
          query: prompt,
          customer: prompt.includes("ACME") ? "ACME" : undefined,
          product: prompt.includes("X100") ? "X100" : undefined,
          quantity: prompt.includes("500") ? 500 : undefined,
        },
        auto_start: true,
      });
      setActiveTaskId(task.id);
      setStatus(task.status);
      const timelineData = await apiClient.get(`/tasks/${task.id}/timeline`);
      setTimeline(timelineData as never);
      const refreshed = await apiClient.get<Task[]>("/tasks");
      setTasks(refreshed);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "发起失败");
    } finally {
      setBusy(false);
    }
  }

  async function openConversation(taskId: string) {
    setActiveTaskId(taskId);
    try {
      const [task, timelineData] = await Promise.all([
        apiClient.get<Task>(`/tasks/${taskId}`),
        apiClient.get(`/tasks/${taskId}/timeline`),
      ]);
      setStatus(task.status);
      setTimeline(timelineData as never);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">AI Copilot</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold text-ink">AI Copilot</h1>
        <p className="mt-1 text-sm text-muted">
          会话 + 执行时间线 + 上下文；实时推送 {connected ? "已连接" : "轮询中"}。
        </p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}

      <div className="grid gap-4 xl:grid-cols-[240px_minmax(0,1fr)_280px]">
        <aside className="border border-line bg-panel p-3">
          <div className="mb-3 text-sm font-medium">会话</div>
          <div className="space-y-2">
            {conversations.map((task) => (
              <button
                key={task.id}
                type="button"
                className={`w-full border px-3 py-2 text-left text-sm ${
                  activeTaskId === task.id ? "border-ink bg-surface" : "border-line"
                }`}
                onClick={() => void openConversation(task.id)}
              >
                <div className="line-clamp-2 font-medium text-ink">{task.title}</div>
                <div className="mt-1 flex items-center justify-between gap-2">
                  <span className="text-xs text-muted">
                    {formatStatusLabel(task.current_step ?? "—")}
                  </span>
                  <StatusBadge status={task.status} />
                </div>
              </button>
            ))}
          </div>
        </aside>

        <section className="space-y-4 border border-line bg-panel p-4">
          <div className="flex flex-wrap gap-2">
            {PRESETS.map((item) => (
              <button
                key={item}
                type="button"
                className="border border-line px-2 py-1 text-xs"
                onClick={() => setPrompt(item)}
              >
                {item}
              </button>
            ))}
          </div>
          <textarea
            className="min-h-24 w-full border border-line bg-white p-3 text-sm"
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
          />
          <div className="flex flex-wrap items-center gap-3">
            <select
              className="border border-line bg-white px-3 py-2 text-sm"
              value={agentId}
              onChange={(event) => setAgentId(event.target.value)}
            >
              {agents.map((agent) => (
                <option key={agent.id} value={agent.id}>
                  {formatAgentName(agent)}
                </option>
              ))}
            </select>
            <button
              type="button"
              className="border border-ink bg-ink px-4 py-2 text-sm text-white disabled:opacity-60"
              disabled={busy}
              onClick={() => void runPrompt()}
            >
              {busy ? "执行中…" : "发起任务"}
            </button>
            {activeTaskId ? (
              <Link href={`/app/tasks/${activeTaskId}`} className="text-sm text-primary">
                打开任务控制台
              </Link>
            ) : null}
          </div>

          <div>
            <div className="mb-2 flex items-center justify-between">
              <h2 className="font-medium">执行时间线</h2>
              {status ? <StatusBadge status={status} /> : null}
            </div>
            <ExecutionTimeline events={timeline} />
          </div>
        </section>

        <aside className="space-y-4 border border-line bg-panel p-4">
          <h2 className="font-medium">上下文面板</h2>
          {activeTask ? (
            <div className="text-xs text-muted">
              任务 {activeTask.id.slice(0, 8)} · {formatStatusLabel(activeTask.status)}
            </div>
          ) : null}
          <div>
            <div className="text-xs text-muted">知识命中</div>
            <div className="mt-2 space-y-2 text-sm">
              {(context?.knowledge || []).flatMap((space) =>
                space.hits.slice(0, 2).map((hit, index) => (
                  <div key={`${space.space_name}-${index}`} className="border border-line p-2">
                    <div className="text-xs text-muted">
                      {space.space_name} · {hit.score}
                    </div>
                    <div className="mt-1 line-clamp-4">{hit.content}</div>
                  </div>
                )),
              )}
              {!context?.knowledge?.length ? <p className="text-sm text-muted">暂无知识命中</p> : null}
            </div>
          </div>
          <div>
            <div className="text-xs text-muted">业务对象</div>
            <div className="mt-2 space-y-2 text-sm">
              {(context?.business_objects || []).map((item) => (
                <div key={`${item.object_type}-${item.source_id}`} className="border border-line p-2">
                  {formatBusinessObjectType(item.object_type)} · {item.name || item.source_id}
                </div>
              ))}
              {!context?.business_objects?.length ? (
                <p className="text-sm text-muted">暂无业务对象</p>
              ) : null}
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
