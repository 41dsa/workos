"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge, formatStatusLabel } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { Agent, Runtime, Task } from "@/lib/api/types-domain";
import { formatAgentName } from "@/lib/i18n/labels";

const NAV = [
  "基本信息",
  "目标",
  "模型",
  "运行时",
  "知识",
  "技能",
  "工具",
  "记忆",
  "权限",
  "风险",
  "审批",
  "触发器",
  "测试",
  "发布",
] as const;

export default function AgentStudioPage() {
  const { user, loading, refresh } = useAuthSession();
  const [agents, setAgents] = useState<Agent[]>([]);
  const [runtimes, setRuntimes] = useState<Runtime[]>([]);
  const [agentId, setAgentId] = useState("");
  const [nav, setNav] = useState<(typeof NAV)[number]>("基本信息");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    Promise.all([
      apiClient.get<Agent[]>("/agents"),
      apiClient.get<Runtime[]>("/runtimes"),
    ])
      .then(([agentData, runtimeData]) => {
        if (cancelled) return;
        setAgents(agentData);
        setRuntimes(runtimeData);
        setAgentId(
          agentData.find((item) => item.code === "sales-agent")?.id ??
            agentData[0]?.id ??
            "",
        );
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  const agent = agents.find((item) => item.id === agentId) ?? null;
  const runtimeLabel = (() => {
    if (!agent?.runtime_id) return "未绑定";
    const runtime = runtimes.find((item) => item.id === agent.runtime_id);
    if (!runtime) return agent.runtime_id;
    return `${runtime.name}（${runtime.code}）`;
  })();

  async function liveTest() {
    if (!agent) return;
    setBusy(true);
    try {
      const task = await apiClient.post<Task>("/tasks", {
        title: `Studio 试跑 · ${formatAgentName(agent)}`,
        agent_id: agent.id,
        description: "Agent Studio 在线试跑",
        risk_level: agent.risk_level,
        input: {
          query: "处理 ACME 500台 X100 询盘",
          customer: "ACME",
          product: "X100",
          quantity: 500,
        },
        auto_start: true,
      });
      setMessage(
        `已创建试跑任务 ${task.id.slice(0, 8)}，状态 ${formatStatusLabel(task.status)}`,
      );
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "试跑失败");
    } finally {
      setBusy(false);
    }
  }

  async function publish() {
    if (!agent) return;
    setBusy(true);
    try {
      await apiClient.post(`/agents/${agent.id}/publish`);
      setMessage(`已发布 ${formatAgentName(agent)}`);
      const data = await apiClient.get<Agent[]>("/agents");
      setAgents(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "发布失败");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">Agent Studio</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold text-ink">Agent Studio</h1>
        <p className="mt-1 text-sm text-muted">左：配置导航 · 中：配置表单 · 右：在线试跑。</p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {message ? <p className="text-sm text-muted">{message}</p> : null}

      <div className="grid gap-4 xl:grid-cols-[200px_minmax(0,1fr)_280px]">
        <aside className="border border-line bg-panel p-3">
          <div className="mb-3 text-sm font-medium">配置导航</div>
          <div className="space-y-1">
            {NAV.map((item) => (
              <button
                key={item}
                type="button"
                className={`block w-full px-3 py-2 text-left text-sm ${
                  nav === item ? "bg-ink text-white" : "hover:bg-surface"
                }`}
                onClick={() => setNav(item)}
              >
                {item}
              </button>
            ))}
          </div>
        </aside>

        <section className="border border-line bg-panel p-4">
          <div className="mb-4 flex flex-wrap items-center gap-3">
            <select
              className="border border-line bg-white px-3 py-2 text-sm"
              value={agentId}
              onChange={(event) => setAgentId(event.target.value)}
            >
              {agents.map((item) => (
                <option key={item.id} value={item.id}>
                  {formatAgentName(item)}
                </option>
              ))}
            </select>
            {agent ? <StatusBadge status={agent.status} /> : null}
          </div>
          {agent ? (
            <div className="space-y-3 text-sm">
              <Field label="当前分区" value={nav} />
              <Field label="名称" value={formatAgentName(agent)} />
              <Field label="编码" value={agent.code} />
              <Field label="目标" value={agent.goal} />
              <Field label="角色" value={agent.role || "—"} />
              <Field label="风险等级" value={formatStatusLabel(agent.risk_level)} />
              <Field label="运行时" value={runtimeLabel} />
              <Field label="技能数" value={String(agent.skill_ids.length)} />
              <Field label="工具数" value={String(agent.tool_ids.length)} />
              <Field label="知识空间" value={String(agent.knowledge_space_ids?.length ?? 0)} />
              <Field label="版本" value={`v${agent.current_version ?? 1}`} />
            </div>
          ) : (
            <p className="text-sm text-muted">请选择 Agent</p>
          )}
        </section>

        <aside className="space-y-3 border border-line bg-panel p-4">
          <h2 className="font-medium">在线试跑</h2>
          <p className="text-sm text-muted">对当前 Agent 发起 ACME 询盘试跑，并支持发布。</p>
          <button
            type="button"
            className="w-full border border-ink bg-ink px-3 py-2 text-sm text-white disabled:opacity-60"
            disabled={busy || !agent}
            onClick={() => void liveTest()}
          >
            试跑
          </button>
          <button
            type="button"
            className="w-full border border-line px-3 py-2 text-sm disabled:opacity-60"
            disabled={busy || !agent}
            onClick={() => void publish()}
          >
            发布
          </button>
        </aside>
      </div>
    </div>
  );
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-xs text-muted">{label}</div>
      <div className="mt-1 border border-line bg-white px-3 py-2">{value}</div>
    </div>
  );
}
