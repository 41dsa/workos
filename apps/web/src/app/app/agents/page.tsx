"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type MouseEvent } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { Agent, Runtime, Task } from "@/lib/api/types-domain";
import { hasPermission } from "@/lib/auth/permissions";
import { formatAgentName, isSystemProtectedAgent } from "@/lib/i18n/labels";

function slugifyAgentCode(name: string): string {
  const ascii = name
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  if (ascii) return ascii.slice(0, 80);
  return `agent-${Date.now().toString(36)}`;
}

export default function AgentsPage() {
  const router = useRouter();
  const { user, loading, refresh, permissionKeys } = useAuthSession();
  const canWrite = hasPermission(permissionKeys, "agent", "write");
  const [agents, setAgents] = useState<Agent[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [runtimes, setRuntimes] = useState<Runtime[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [busy, setBusy] = useState(false);
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [role, setRole] = useState("数字员工");
  const [goal, setGoal] = useState("");
  const [description, setDescription] = useState("");
  const [systemPrompt, setSystemPrompt] = useState("");
  const [riskLevel, setRiskLevel] = useState("R2");
  const [runtimeId, setRuntimeId] = useState("");

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    Promise.all([
      apiClient.get<Agent[]>("/agents"),
      apiClient.get<Task[]>("/tasks"),
      apiClient.get<Runtime[]>("/runtimes").catch(() => [] as Runtime[]),
    ])
      .then(([agentData, taskData, runtimeData]) => {
        if (cancelled) return;
        setAgents(agentData);
        setTasks(taskData);
        setRuntimes(runtimeData);
        setRuntimeId((prev) => {
          if (prev) return prev;
          const preferred =
            runtimeData.find((item) => item.provider === "deepseek" && item.status === "active")
            ?? runtimeData.find((item) => item.status === "active")
            ?? runtimeData[0];
          return preferred?.id || "";
        });
        setError(null);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  async function deleteAgent(agent: Agent, event: MouseEvent) {
    event.preventDefault();
    event.stopPropagation();
    if (!canWrite || isSystemProtectedAgent(agent.code)) return;
    const label = formatAgentName(agent);
    if (!window.confirm(`确认删除「${label}」？删除后列表不再展示，历史任务仍保留。`)) {
      return;
    }
    setBusy(true);
    try {
      await apiClient.delete(`/agents/${agent.id}`);
      setAgents((prev) => prev.filter((item) => item.id !== agent.id));
      setMessage(`已删除「${label}」`);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "删除失败");
    } finally {
      setBusy(false);
    }
  }

  async function createAgent() {
    if (!canWrite) return;
    const agentName = name.trim();
    const agentGoal = goal.trim();
    const agentCode = (code.trim() || slugifyAgentCode(agentName)).slice(0, 100);
    if (!agentName || !agentGoal || !agentCode) {
      setError("请填写名称与目标");
      return;
    }
    setBusy(true);
    try {
      const created = await apiClient.post<Agent>("/agents", {
        name: agentName,
        code: agentCode,
        goal: agentGoal,
        description: description.trim() || agentGoal,
        role: role.trim() || null,
        risk_level: riskLevel,
        runtime_id: runtimeId || null,
        system_prompt: systemPrompt.trim() || `You are ${agentName}.`,
      });
      setMessage(`已创建「${created.name}」，可继续配置 Skill / Tool`);
      setError(null);
      setShowCreate(false);
      setName("");
      setCode("");
      setGoal("");
      setDescription("");
      setSystemPrompt("");
      setRole("数字员工");
      setRiskLevel("R2");
      router.push(`/app/agents/${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建失败");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">AI 员工</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-ink">AI 员工</h1>
          <p className="mt-1 text-sm text-muted">
            统一管理客服、内容、会议、企业知识、数据分析、竞品研究等数字员工；详情页查看 Skill / Tool /
            任务与 Trace。
          </p>
        </div>
        {canWrite ? (
          <button
            type="button"
            className="border border-ink bg-ink px-4 py-2 text-sm text-white"
            onClick={() => {
              setShowCreate((value) => !value);
              setError(null);
              setMessage(null);
            }}
          >
            {showCreate ? "收起" : "+ 新建 AI 员工"}
          </button>
        ) : null}
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {message ? <p className="text-sm text-muted">{message}</p> : null}

      {showCreate && canWrite ? (
        <section className="border border-line bg-panel p-4">
          <h2 className="font-medium text-ink">新建 AI 员工</h2>
          <p className="mt-1 text-xs text-muted">
            创建后进入详情配置并保存发布。未绑合适 Skill/Tool 时，默认走「理解请求 → 生成结果」：仅用
            System Prompt + DeepSeek，不调企业系统。复杂业务请再绑 Tool 或基于六产品 Agent 扩展。
          </p>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            <label className="block text-sm">
              <span className="text-xs text-muted">名称</span>
              <input
                className="mt-1 w-full border border-line bg-white px-3 py-2"
                value={name}
                onChange={(event) => {
                  const next = event.target.value;
                  setName(next);
                  if (!code.trim()) setCode(slugifyAgentCode(next));
                }}
                placeholder="例如：售后质检助手"
              />
            </label>
            <label className="block text-sm">
              <span className="text-xs text-muted">Code（唯一）</span>
              <input
                className="mt-1 w-full border border-line bg-white px-3 py-2 font-mono text-xs"
                value={code}
                onChange={(event) => setCode(event.target.value)}
                placeholder="after-sales-qc-agent"
              />
            </label>
            <label className="block text-sm">
              <span className="text-xs text-muted">角色</span>
              <input
                className="mt-1 w-full border border-line bg-white px-3 py-2"
                value={role}
                onChange={(event) => setRole(event.target.value)}
              />
            </label>
            <label className="block text-sm">
              <span className="text-xs text-muted">默认风险</span>
              <select
                className="mt-1 w-full border border-line bg-white px-3 py-2"
                value={riskLevel}
                onChange={(event) => setRiskLevel(event.target.value)}
              >
                {["R0", "R1", "R2", "R3", "R4", "R5"].map((level) => (
                  <option key={level} value={level}>
                    {level}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm md:col-span-2">
              <span className="text-xs text-muted">目标 goal</span>
              <textarea
                className="mt-1 min-h-20 w-full border border-line bg-white px-3 py-2 text-sm"
                value={goal}
                onChange={(event) => setGoal(event.target.value)}
                placeholder="这个数字员工要完成什么业务目标？"
              />
            </label>
            <label className="block text-sm md:col-span-2">
              <span className="text-xs text-muted">描述（可选）</span>
              <input
                className="mt-1 w-full border border-line bg-white px-3 py-2"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                placeholder="默认与目标相同"
              />
            </label>
            <label className="block text-sm md:col-span-2">
              <span className="text-xs text-muted">System Prompt（可选，会注入 LLM）</span>
              <textarea
                className="mt-1 min-h-20 w-full border border-line bg-white px-3 py-2 font-mono text-xs"
                value={systemPrompt}
                onChange={(event) => setSystemPrompt(event.target.value)}
                placeholder="You are ..."
              />
            </label>
            <label className="block text-sm md:col-span-2">
              <span className="text-xs text-muted">Runtime</span>
              <select
                className="mt-1 w-full border border-line bg-white px-3 py-2"
                value={runtimeId}
                onChange={(event) => setRuntimeId(event.target.value)}
              >
                <option value="">不绑定</option>
                {runtimes.map((runtime) => (
                  <option key={runtime.id} value={runtime.id}>
                    {runtime.name}（{runtime.provider} · {runtime.status}）
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className="mt-3 flex gap-2">
            <button
              type="button"
              disabled={busy}
              className="border border-ink bg-ink px-4 py-2 text-sm text-white disabled:opacity-60"
              onClick={() => void createAgent()}
            >
              创建并进入配置
            </button>
            <button
              type="button"
              className="border border-line px-4 py-2 text-sm"
              onClick={() => setShowCreate(false)}
            >
              取消
            </button>
          </div>
        </section>
      ) : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {agents.map((agent) => {
          const related = tasks.filter((task) => task.agent_id === agent.id);
          const success = related.filter((task) => task.status === "COMPLETED").length;
          const rate = related.length ? Math.round((success / related.length) * 100) : 0;
          const canDelete = canWrite && !isSystemProtectedAgent(agent.code);
          return (
            <div
              key={agent.id}
              className="relative border border-line bg-panel p-4 hover:border-ink"
            >
              <Link href={`/app/agents/${agent.id}`} className="block">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="font-semibold text-ink">{formatAgentName(agent)}</div>
                    <div className="mt-1 text-xs text-muted">
                      {agent.code} · {agent.role || "数字员工"}
                    </div>
                    {agent.code === "data-agent" ? (
                      <div className="mt-2 text-xs text-primary">运营统计 · 订单/销售/工单/物流</div>
                    ) : null}
                    {agent.code === "knowledge-agent" ? (
                      <div className="mt-2 text-xs text-primary">
                        企业知识 · Dify RAG / 失败时本地检索 + DeepSeek 整理
                      </div>
                    ) : null}
                    {agent.code === "research-agent" ? (
                      <div className="mt-2 text-xs text-primary">竞品研究 · web_search</div>
                    ) : null}
                    {agent.code === "customer-service-agent" ? (
                      <div className="mt-2 text-xs text-primary">客诉处理 · 回复需 R4 审批</div>
                    ) : null}
                    {agent.code === "content-agent" ? (
                      <div className="mt-2 text-xs text-primary">内容成稿 · 发布需 R4 审批</div>
                    ) : null}
                    {agent.code === "meeting-agent" ? (
                      <div className="mt-2 text-xs text-primary">会议纪要 · 行动项提取</div>
                    ) : null}
                  </div>
                  <StatusBadge status={agent.status} />
                </div>
                <p className="mt-3 line-clamp-3 text-sm text-muted">{agent.goal}</p>
                <div className="mt-4 flex flex-wrap gap-3 text-xs text-muted">
                  <span>风险 {agent.risk_level}</span>
                  <span>Skills {agent.skill_ids.length}</span>
                  <span>Tools {agent.tool_ids.length}</span>
                  <span>Tasks {related.length}</span>
                  <span>成功率 {rate}%</span>
                </div>
              </Link>
              {canDelete ? (
                <button
                  type="button"
                  disabled={busy}
                  className="mt-3 border border-line px-2 py-1 text-xs text-danger hover:border-danger disabled:opacity-60"
                  onClick={(event) => void deleteAgent(agent, event)}
                >
                  删除
                </button>
              ) : null}
            </div>
          );
        })}
        {canWrite && !showCreate ? (
          <button
            type="button"
            className="border border-dashed border-line bg-panel p-4 text-left hover:border-ink"
            onClick={() => setShowCreate(true)}
          >
            <div className="text-lg font-semibold text-ink">+ 新建 AI 员工</div>
            <p className="mt-2 text-sm text-muted">创建草稿员工，再配置 Runtime / Skill / Tool。</p>
          </button>
        ) : null}
      </div>
    </div>
  );
}
