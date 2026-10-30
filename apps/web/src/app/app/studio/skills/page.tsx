"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge, formatStatusLabel } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type {
  Agent,
  KnowledgeSpace,
  Runtime,
  Skill,
  Task,
  Tool,
} from "@/lib/api/types-domain";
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

type NavKey = (typeof NAV)[number];

type FormState = {
  name: string;
  code: string;
  description: string;
  goal: string;
  role: string;
  risk_level: string;
  runtime_id: string;
  system_prompt: string;
  skill_ids: string[];
  tool_ids: string[];
  knowledge_space_ids: string[];
};

const RISK_OPTIONS = ["R0", "R1", "R2", "R3", "R4", "R5"] as const;

function emptyForm(): FormState {
  return {
    name: "",
    code: "",
    description: "",
    goal: "",
    role: "",
    risk_level: "R2",
    runtime_id: "",
    system_prompt: "",
    skill_ids: [],
    tool_ids: [],
    knowledge_space_ids: [],
  };
}

function formFromAgent(agent: Agent): FormState {
  const currentVersion = agent.versions?.find(
    (item) => item.version === (agent.current_version ?? 1),
  );
  return {
    name: agent.name,
    code: agent.code,
    description: agent.description ?? "",
    goal: agent.goal,
    role: agent.role ?? "",
    risk_level: agent.risk_level,
    runtime_id: agent.runtime_id ?? "",
    system_prompt: currentVersion?.system_prompt ?? "",
    skill_ids: [...agent.skill_ids],
    tool_ids: [...agent.tool_ids],
    knowledge_space_ids: [...(agent.knowledge_space_ids ?? [])],
  };
}

export default function AgentStudioPage() {
  const { user, loading, refresh } = useAuthSession();
  const [agents, setAgents] = useState<Agent[]>([]);
  const [runtimes, setRuntimes] = useState<Runtime[]>([]);
  const [skills, setSkills] = useState<Skill[]>([]);
  const [tools, setTools] = useState<Tool[]>([]);
  const [knowledgeSpaces, setKnowledgeSpaces] = useState<KnowledgeSpace[]>([]);
  const [agentId, setAgentId] = useState("");
  const [nav, setNav] = useState<NavKey>("基本信息");
  const [form, setForm] = useState<FormState>(emptyForm);
  const [dirty, setDirty] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    Promise.all([
      apiClient.get<Agent[]>("/agents"),
      apiClient.get<Runtime[]>("/runtimes"),
      apiClient.get<Skill[]>("/skills"),
      apiClient.get<Tool[]>("/tools"),
      apiClient.get<KnowledgeSpace[]>("/knowledge"),
    ])
      .then(([agentData, runtimeData, skillData, toolData, knowledgeData]) => {
        if (cancelled) return;
        setAgents(agentData);
        setRuntimes(runtimeData);
        setSkills(skillData);
        setTools(toolData);
        setKnowledgeSpaces(knowledgeData);
        const initialId =
          agentData.find((item) => item.code === "sales-agent")?.id ??
          agentData[0]?.id ??
          "";
        setAgentId(initialId);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  useEffect(() => {
    const selected = agents.find((item) => item.id === agentId);
    if (!selected) {
      setForm(emptyForm());
      setDirty(false);
      return;
    }
    setForm(formFromAgent(selected));
    setDirty(false);
  }, [agentId, agents]);

  const agent = agents.find((item) => item.id === agentId) ?? null;

  function patchForm(partial: Partial<FormState>) {
    setForm((prev) => ({ ...prev, ...partial }));
    setDirty(true);
  }

  function toggleId(field: "skill_ids" | "tool_ids" | "knowledge_space_ids", id: string) {
    setForm((prev) => {
      const current = prev[field];
      const next = current.includes(id)
        ? current.filter((item) => item !== id)
        : [...current, id];
      return { ...prev, [field]: next };
    });
    setDirty(true);
  }

  async function save() {
    if (!agent) return;
    setBusy(true);
    try {
      const updated = await apiClient.put<Agent>(`/agents/${agent.id}`, {
        name: form.name.trim(),
        goal: form.goal.trim(),
        description: form.description.trim() || null,
        role: form.role.trim() || null,
        risk_level: form.risk_level,
        runtime_id: form.runtime_id || null,
        system_prompt: form.system_prompt.trim() || null,
        skill_ids: form.skill_ids,
        tool_ids: form.tool_ids,
        knowledge_space_ids: form.knowledge_space_ids,
      });
      const data = await apiClient.get<Agent[]>("/agents");
      setAgents(data);
      setAgentId(updated.id);
      setDirty(false);
      setMessage(
        `已保存 ${formatAgentName(updated)}（状态 ${formatStatusLabel(updated.status)}，需重新发布后生效）`,
      );
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "保存失败");
    } finally {
      setBusy(false);
    }
  }

  async function liveTest() {
    if (!agent) return;
    if (dirty) {
      setError("请先保存配置再试跑");
      return;
    }
    setBusy(true);
    try {
      const task = await apiClient.post<Task>("/tasks", {
        title: `Studio 试跑 · ${formatAgentName(agent)}`,
        agent_id: agent.id,
        description: "Agent Studio 在线试跑",
        risk_level: form.risk_level,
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
    if (dirty) {
      setError("请先保存配置再发布");
      return;
    }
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
        <p className="mt-1 text-sm text-muted">左：配置导航 · 中：可编辑表单 · 右：在线试跑。</p>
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
              onChange={(event) => {
                if (dirty && !window.confirm("有未保存修改，切换 Agent 将丢弃，继续？")) {
                  return;
                }
                setAgentId(event.target.value);
              }}
            >
              {agents.map((item) => (
                <option key={item.id} value={item.id}>
                  {formatAgentName(item)}
                </option>
              ))}
            </select>
            {agent ? <StatusBadge status={agent.status} /> : null}
            {dirty ? <span className="text-xs text-warning">未保存</span> : null}
            <button
              type="button"
              className="ml-auto border border-ink bg-ink px-3 py-2 text-sm text-white disabled:opacity-60"
              disabled={busy || !agent || !dirty}
              onClick={() => void save()}
            >
              保存
            </button>
          </div>

          {agent ? (
            <StudioForm
              nav={nav}
              form={form}
              agent={agent}
              runtimes={runtimes}
              skills={skills}
              tools={tools}
              knowledgeSpaces={knowledgeSpaces}
              onPatch={patchForm}
              onToggleId={toggleId}
              onNav={setNav}
              onSave={() => void save()}
              onPublish={() => void publish()}
              busy={busy}
              dirty={dirty}
            />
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

function StudioForm({
  nav,
  form,
  agent,
  runtimes,
  skills,
  tools,
  knowledgeSpaces,
  onPatch,
  onToggleId,
  onNav,
  onSave,
  onPublish,
  busy,
  dirty,
}: {
  nav: NavKey;
  form: FormState;
  agent: Agent;
  runtimes: Runtime[];
  skills: Skill[];
  tools: Tool[];
  knowledgeSpaces: KnowledgeSpace[];
  onPatch: (partial: Partial<FormState>) => void;
  onToggleId: (field: "skill_ids" | "tool_ids" | "knowledge_space_ids", id: string) => void;
  onNav: (nav: NavKey) => void;
  onSave: () => void;
  onPublish: () => void;
  busy: boolean;
  dirty: boolean;
}) {
  if (nav === "基本信息") {
    return (
      <div className="space-y-3 text-sm">
        <InputField
          label="名称"
          value={form.name}
          onChange={(value) => onPatch({ name: value })}
        />
        <ReadOnlyField label="编码" value={form.code} hint="编码创建后不可修改" />
        <TextAreaField
          label="描述"
          value={form.description}
          onChange={(value) => onPatch({ description: value })}
        />
        <InputField
          label="角色"
          value={form.role}
          onChange={(value) => onPatch({ role: value })}
        />
        <ReadOnlyField label="版本" value={`v${agent.current_version ?? 1}`} />
      </div>
    );
  }

  if (nav === "目标") {
    return (
      <div className="space-y-3 text-sm">
        <TextAreaField
          label="目标"
          value={form.goal}
          rows={6}
          onChange={(value) => onPatch({ goal: value })}
        />
      </div>
    );
  }

  if (nav === "模型") {
    return (
      <div className="space-y-3 text-sm">
        <TextAreaField
          label="系统提示词"
          value={form.system_prompt}
          rows={10}
          onChange={(value) => onPatch({ system_prompt: value })}
        />
        <p className="text-xs text-muted">保存后写入当前版本；发布后对执行生效。</p>
      </div>
    );
  }

  if (nav === "运行时") {
    return (
      <div className="space-y-3 text-sm">
        <label className="block">
          <div className="text-xs text-muted">运行时</div>
          <select
            className="mt-1 w-full border border-line bg-white px-3 py-2"
            value={form.runtime_id}
            onChange={(event) => onPatch({ runtime_id: event.target.value })}
          >
            <option value="">未绑定</option>
            {runtimes.map((runtime) => (
              <option key={runtime.id} value={runtime.id}>
                {runtime.name}（{runtime.code}）
              </option>
            ))}
          </select>
        </label>
      </div>
    );
  }

  if (nav === "知识") {
    return (
      <CheckboxList
        items={knowledgeSpaces.map((item) => ({
          id: item.id,
          title: item.name,
          subtitle: item.description || item.visibility,
        }))}
        selected={form.knowledge_space_ids}
        onToggle={(id) => onToggleId("knowledge_space_ids", id)}
        empty="暂无知识空间"
      />
    );
  }

  if (nav === "技能") {
    return (
      <CheckboxList
        items={skills.map((item) => ({
          id: item.id,
          title: item.name,
          subtitle: `${item.code} · ${formatStatusLabel(item.risk_level)}`,
        }))}
        selected={form.skill_ids}
        onToggle={(id) => onToggleId("skill_ids", id)}
        empty="暂无技能"
      />
    );
  }

  if (nav === "工具") {
    return (
      <CheckboxList
        items={tools.map((item) => ({
          id: item.id,
          title: item.name,
          subtitle: `${item.code} · ${item.type} · ${formatStatusLabel(item.risk_level)}`,
        }))}
        selected={form.tool_ids}
        onToggle={(id) => onToggleId("tool_ids", id)}
        empty="暂无工具"
      />
    );
  }

  if (nav === "风险") {
    return (
      <div className="space-y-3 text-sm">
        <label className="block">
          <div className="text-xs text-muted">风险等级</div>
          <select
            className="mt-1 w-full border border-line bg-white px-3 py-2"
            value={form.risk_level}
            onChange={(event) => onPatch({ risk_level: event.target.value })}
          >
            {RISK_OPTIONS.map((level) => (
              <option key={level} value={level}>
                {formatStatusLabel(level)}
              </option>
            ))}
          </select>
        </label>
        <p className="text-xs text-muted">
          R3 起检查权限；R4/R5 默认进入人工审批。完整规则见治理中心「风险规则」。
        </p>
      </div>
    );
  }

  if (nav === "审批") {
    return (
      <HintPanel
        title="审批策略"
        body="Agent 执行中若动作达到 R4（对外发送）或 R5（财务/合同/付款），系统会自动创建审批单，等待批准后继续。"
        actionLabel="查看风险配置"
        onAction={() => onNav("风险")}
      />
    );
  }

  if (nav === "记忆" || nav === "权限" || nav === "触发器") {
    const copy: Record<"记忆" | "权限" | "触发器", string> = {
      记忆: "记忆范围与过期策略将在 Memory 模块完善；当前执行仍使用 Context Fabric 注入的 memories。",
      权限: "Agent 数据访问遵循 User ∩ Agent ∩ Object ∩ Data Policy；细粒度权限在治理中心维护。",
      触发器: "事件触发与 Workflow 订阅在自动化中心配置；此处预留 Agent 级触发绑定。",
    };
    return <HintPanel title={nav} body={copy[nav]} />;
  }

  if (nav === "测试") {
    return (
      <HintPanel
        title="在线试跑"
        body="保存配置后，使用右侧「试跑」发起 ACME 询盘任务，可在任务详情与时间线观察执行过程。"
      />
    );
  }

  return (
    <div className="space-y-3 text-sm">
      <HintPanel
        title="发布"
        body={`当前状态：${formatStatusLabel(agent.status)}。保存修改后状态会变为草稿，需点击发布后才会对外生效。`}
      />
      <div className="flex gap-2">
        <button
          type="button"
          className="border border-ink bg-ink px-3 py-2 text-white disabled:opacity-60"
          disabled={busy || !dirty}
          onClick={onSave}
        >
          保存
        </button>
        <button
          type="button"
          className="border border-line px-3 py-2 disabled:opacity-60"
          disabled={busy || dirty}
          onClick={onPublish}
        >
          发布
        </button>
      </div>
    </div>
  );
}

function InputField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="block">
      <div className="text-xs text-muted">{label}</div>
      <input
        className="mt-1 w-full border border-line bg-white px-3 py-2"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}

function TextAreaField({
  label,
  value,
  onChange,
  rows = 4,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  rows?: number;
}) {
  return (
    <label className="block">
      <div className="text-xs text-muted">{label}</div>
      <textarea
        className="mt-1 w-full border border-line bg-white px-3 py-2"
        rows={rows}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}

function ReadOnlyField({
  label,
  value,
  hint,
}: {
  label: string;
  value: string;
  hint?: string;
}) {
  return (
    <div>
      <div className="text-xs text-muted">{label}</div>
      <div className="mt-1 border border-line bg-surface px-3 py-2 text-muted">{value}</div>
      {hint ? <p className="mt-1 text-xs text-muted">{hint}</p> : null}
    </div>
  );
}

function CheckboxList({
  items,
  selected,
  onToggle,
  empty,
}: {
  items: Array<{ id: string; title: string; subtitle?: string }>;
  selected: string[];
  onToggle: (id: string) => void;
  empty: string;
}) {
  if (items.length === 0) {
    return <p className="text-sm text-muted">{empty}</p>;
  }
  return (
    <div className="max-h-[28rem] space-y-2 overflow-auto text-sm">
      {items.map((item) => {
        const checked = selected.includes(item.id);
        return (
          <label
            key={item.id}
            className={`flex cursor-pointer items-start gap-3 border px-3 py-2 ${
              checked ? "border-ink bg-surface" : "border-line bg-white"
            }`}
          >
            <input
              type="checkbox"
              className="mt-1"
              checked={checked}
              onChange={() => onToggle(item.id)}
            />
            <span>
              <span className="block font-medium text-ink">{item.title}</span>
              {item.subtitle ? (
                <span className="block text-xs text-muted">{item.subtitle}</span>
              ) : null}
            </span>
          </label>
        );
      })}
    </div>
  );
}

function HintPanel({
  title,
  body,
  actionLabel,
  onAction,
}: {
  title: string;
  body: string;
  actionLabel?: string;
  onAction?: () => void;
}) {
  return (
    <div className="space-y-3 text-sm">
      <div>
        <div className="font-medium text-ink">{title}</div>
        <p className="mt-2 text-muted">{body}</p>
      </div>
      {actionLabel && onAction ? (
        <button
          type="button"
          className="border border-line px-3 py-2 text-sm"
          onClick={onAction}
        >
          {actionLabel}
        </button>
      ) : null}
    </div>
  );
}
