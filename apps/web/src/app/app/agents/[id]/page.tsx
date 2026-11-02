"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type {
  Agent,
  KnowledgeSpace,
  Runtime,
  RuntimeResource,
  Skill,
  Task,
  Tool,
  Trace,
} from "@/lib/api/types-domain";
import { formatAgentName, isSystemProtectedAgent } from "@/lib/i18n/labels";
import { hasPermission } from "@/lib/auth/permissions";

const TABS = [
  "配置",
  "概览",
  "表现",
  "技能",
  "工具",
  "知识",
  "运行时",
  "任务",
  "Trace",
  "版本",
] as const;

const RISK_OPTIONS = ["R0", "R1", "R2", "R3", "R4", "R5"] as const;

const CS_FLOW = [
  { step: "查客户 / 订单 / 物流", via: "WorkOS Tool → PostgreSQL" },
  { step: "创建工单", via: "WorkOS Tool（R3）" },
  { step: "起草回复", via: "Runtime Resource（Dify 工作流；失败回退本地模板）" },
  { step: "回复客户", via: "WorkOS Tool（R4 审批后执行）" },
];

type EditorState = {
  name: string;
  goal: string;
  description: string;
  role: string;
  risk_level: string;
  runtime_id: string;
  system_prompt: string;
  skill_ids: string[];
  tool_ids: string[];
  knowledge_space_ids: string[];
  draft_resource_id: string;
  enable_runtime_draft: boolean;
};

type PlanPreviewStep = {
  id: string;
  title: string;
  type: string;
  tool_code?: string | null;
  risk_level?: string | null;
};

type NewToolForm = {
  name: string;
  code: string;
  endpoint: string;
  risk_level: string;
  description: string;
};

function editorFromAgent(agent: Agent): EditorState {
  const version =
    (agent.versions || []).find((item) => item.version === (agent.current_version ?? 1))
    || agent.versions?.[0];
  const config = version?.config || {};
  return {
    name: agent.name,
    goal: agent.goal,
    description: agent.description || "",
    role: agent.role || "",
    risk_level: agent.risk_level,
    runtime_id: agent.runtime_id || "",
    system_prompt: version?.system_prompt || "",
    skill_ids: [...agent.skill_ids],
    tool_ids: [...agent.tool_ids],
    knowledge_space_ids: [...(agent.knowledge_space_ids || [])],
    draft_resource_id:
      typeof config.draft_resource_id === "string" ? config.draft_resource_id : "",
    enable_runtime_draft: config.enable_runtime_draft !== false,
  };
}

function toggleId(list: string[], id: string): string[] {
  return list.includes(id) ? list.filter((item) => item !== id) : [...list, id];
}

export default function AgentDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const { user, loading, refresh, permissionKeys } = useAuthSession();
  const canWrite = hasPermission(permissionKeys, "agent", "write");
  const [agent, setAgent] = useState<Agent | null>(null);
  const [editor, setEditor] = useState<EditorState | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [traces, setTraces] = useState<Trace[]>([]);
  const [tools, setTools] = useState<Tool[]>([]);
  const [skills, setSkills] = useState<Skill[]>([]);
  const [spaces, setSpaces] = useState<KnowledgeSpace[]>([]);
  const [runtimes, setRuntimes] = useState<Runtime[]>([]);
  const [resources, setResources] = useState<RuntimeResource[]>([]);
  const [tab, setTab] = useState<(typeof TABS)[number]>("配置");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [planPreview, setPlanPreview] = useState<PlanPreviewStep[]>([]);
  const [newTool, setNewTool] = useState<NewToolForm>({
    name: "",
    code: "",
    endpoint: "",
    risk_level: "R1",
    description: "",
  });
  const [creatingTool, setCreatingTool] = useState(false);

  async function loadAll() {
    const [agentData, taskData, traceData, toolData, skillData, spaceData, runtimeData] =
      await Promise.all([
        apiClient.get<Agent>(`/agents/${params.id}`),
        apiClient.get<Task[]>("/tasks"),
        apiClient.get<Trace[]>("/observability/traces?limit=50"),
        apiClient.get<Tool[]>("/tools"),
        apiClient.get<Skill[]>("/skills"),
        apiClient.get<KnowledgeSpace[]>("/knowledge"),
        apiClient.get<Runtime[]>("/runtimes"),
      ]);
    setAgent(agentData);
    setEditor(editorFromAgent(agentData));
    setTasks(taskData.filter((task) => task.agent_id === agentData.id));
    setTraces(
      traceData.filter((trace) =>
        taskData.some((task) => task.agent_id === agentData.id && task.id === trace.root_id),
      ),
    );
    setTools(toolData);
    setSkills(skillData);
    setSpaces(spaceData);
    setRuntimes(runtimeData);
    if (agentData.runtime_id) {
      const resourceData = await apiClient.get<RuntimeResource[]>(
        `/runtimes/${agentData.runtime_id}/resources`,
      );
      setResources(resourceData);
    } else {
      setResources([]);
    }
  }

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    loadAll()
      .then(() => {
        if (!cancelled) setError(null);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- reload when route/user changes
  }, [user, params.id]);

  useEffect(() => {
    if (!editor?.runtime_id) {
      setResources([]);
      return;
    }
    let cancelled = false;
    apiClient
      .get<RuntimeResource[]>(`/runtimes/${editor.runtime_id}/resources`)
      .then((data) => {
        if (!cancelled) setResources(data);
      })
      .catch(() => {
        if (!cancelled) setResources([]);
      });
    return () => {
      cancelled = true;
    };
  }, [editor?.runtime_id]);

  useEffect(() => {
    if (!agent || !editor || agent.code !== "customer-service-agent") {
      setPlanPreview([]);
      return;
    }
    let cancelled = false;
    const selectedResource = resources.find((item) => item.id === editor.draft_resource_id);
    apiClient
      .post<{ steps: PlanPreviewStep[] }>(`/agents/${agent.id}/preview-plan`, {
        tool_ids: editor.tool_ids,
        version_config: {
          enable_runtime_draft: editor.enable_runtime_draft,
          draft_resource_id: editor.draft_resource_id || null,
          draft_resource_external_id: selectedResource?.resource_id || null,
        },
      })
      .then((data) => {
        if (!cancelled) setPlanPreview(data.steps || []);
      })
      .catch(() => {
        if (!cancelled) setPlanPreview([]);
      });
    return () => {
      cancelled = true;
    };
  }, [
    agent,
    editor?.tool_ids,
    editor?.enable_runtime_draft,
    editor?.draft_resource_id,
    resources,
  ]);

  const currentVersion = useMemo(() => {
    if (!agent) return null;
    return (
      (agent.versions || []).find((item) => item.version === (agent.current_version ?? 1))
      || agent.versions?.[0]
      || null
    );
  }, [agent]);

  const boundTools = useMemo(() => {
    if (!agent) return [];
    const byId = new Map(tools.map((item) => [item.id, item]));
    return agent.tool_ids.map(
      (id) =>
        byId.get(id) || {
          id,
          name: id,
          code: id,
          risk_level: "—",
          type: "unknown",
          enabled: true,
        },
    );
  }, [agent, tools]);

  const boundSkills = useMemo(() => {
    if (!agent) return [];
    const byId = new Map(skills.map((item) => [item.id, item]));
    return agent.skill_ids.map(
      (id) => byId.get(id) || { id, name: id, code: id, risk_level: "—", status: "—" },
    );
  }, [agent, skills]);

  const boundSpaces = useMemo(() => {
    if (!agent) return [];
    const ids = agent.knowledge_space_ids || [];
    const byId = new Map(spaces.map((item) => [item.id, item]));
    return ids.map(
      (id) => byId.get(id) || { id, name: id, visibility: "—", description: null, document_count: 0 },
    );
  }, [agent, spaces]);

  const boundRuntime = useMemo(() => {
    if (!agent?.runtime_id) return null;
    return runtimes.find((item) => item.id === agent.runtime_id) || null;
  }, [agent, runtimes]);

  const draftResource = useMemo(() => {
    const config = currentVersion?.config || {};
    const byUuid = typeof config.draft_resource_id === "string" ? config.draft_resource_id : null;
    const byExternal =
      typeof config.draft_resource_external_id === "string"
        ? config.draft_resource_external_id
        : null;
    if (byUuid) {
      const hit = resources.find((item) => item.id === byUuid);
      if (hit) return hit;
    }
    if (byExternal) {
      const hit = resources.find((item) => item.resource_id === byExternal);
      if (hit) return hit;
    }
    return null;
  }, [currentVersion, resources]);

  async function saveConfig(publishAfter = false) {
    if (!agent || !editor) return;
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      const selectedResource = resources.find((item) => item.id === editor.draft_resource_id);
      const updated = await apiClient.put<Agent>(`/agents/${agent.id}`, {
        name: editor.name.trim(),
        goal: editor.goal.trim(),
        description: editor.description.trim() || null,
        role: editor.role.trim() || null,
        risk_level: editor.risk_level,
        runtime_id: editor.runtime_id || null,
        system_prompt: editor.system_prompt,
        skill_ids: editor.skill_ids,
        tool_ids: editor.tool_ids,
        knowledge_space_ids: editor.knowledge_space_ids,
        version_config: {
          draft_resource_id: editor.draft_resource_id || null,
          draft_resource_external_id: selectedResource?.resource_id || null,
          enable_runtime_draft: editor.enable_runtime_draft,
        },
      });
      let next = updated;
      if (publishAfter) {
        next = await apiClient.post<Agent>(`/agents/${agent.id}/publish`);
      }
      setAgent(next);
      setEditor(editorFromAgent(next));
      setMessage(publishAfter ? "已保存并发布" : "已保存（状态为草稿，可再点发布）");
    } catch (err) {
      setError(err instanceof Error ? err.message : "保存失败");
    } finally {
      setSaving(false);
    }
  }

  const successTasks = useMemo(
    () =>
      [...tasks]
        .filter((task) => task.status === "COMPLETED")
        .sort((a, b) => String(b.created_at || "").localeCompare(String(a.created_at || ""))),
    [tasks],
  );
  const failedTasks = useMemo(
    () =>
      [...tasks]
        .filter((task) => task.status === "FAILED" || task.status === "CANCELLED")
        .sort((a, b) => String(b.created_at || "").localeCompare(String(a.created_at || ""))),
    [tasks],
  );
  const success = successTasks.length;
  const failed = failedTasks.length;
  const rate = tasks.length ? Math.round((success / tasks.length) * 100) : 0;
  const isCs = agent?.code === "customer-service-agent";

  function renderTaskRows(list: Task[], emptyText: string) {
    const rows = list.slice(0, 8);
    if (!rows.length) {
      return <p className="text-sm text-muted">{emptyText}</p>;
    }
    return (
      <ul className="space-y-2">
        {rows.map((task) => (
          <li key={task.id}>
            <Link
              href={`/app/tasks/${task.id}`}
              className="flex items-start justify-between gap-3 border border-line px-3 py-2 hover:bg-slate-50"
            >
              <div className="min-w-0">
                <div className="truncate text-sm text-ink">{task.title}</div>
                <div className="mt-0.5 text-xs text-muted">
                  {task.risk_level ? `风险 ${task.risk_level}` : "风险 —"}
                  {task.created_at
                    ? ` · ${new Date(task.created_at).toLocaleString("zh-CN")}`
                    : ""}
                </div>
              </div>
              <StatusBadge status={task.status} />
            </Link>
          </li>
        ))}
      </ul>
    );
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) return <LoginPanel onSuccess={() => void refresh()} />;
  if (!agent && !error) return <p className="text-sm text-muted">加载 Agent…</p>;

  return (
    <div className="space-y-6">
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {message ? <p className="text-sm text-emerald-700">{message}</p> : null}
      {agent && editor ? (
        <>
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <Link href="/app/agents" className="text-sm text-primary">
                ← AI 员工
              </Link>
              <h1 className="mt-2 text-2xl font-semibold text-ink">{formatAgentName(agent)}</h1>
              <p className="mt-1 text-sm text-muted">{agent.goal}</p>
              <p className="mt-1 text-xs text-muted">编码 {agent.code}（只读）</p>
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
            {tab === "配置" ? (
              <div className="space-y-6">
                <p className="text-xs text-muted">
                  Seed 只提供初始值。可在此修改并保存；保存后变为草稿，点「保存并发布」立即生效。
                </p>

                <section className="grid gap-3 md:grid-cols-2">
                  <label className="block">
                    <span className="text-xs text-muted">名称</span>
                    <input
                      className="mt-1 w-full border border-line bg-white px-3 py-2"
                      value={editor.name}
                      onChange={(event) =>
                        setEditor({ ...editor, name: event.target.value })
                      }
                    />
                  </label>
                  <label className="block">
                    <span className="text-xs text-muted">角色</span>
                    <input
                      className="mt-1 w-full border border-line bg-white px-3 py-2"
                      value={editor.role}
                      onChange={(event) =>
                        setEditor({ ...editor, role: event.target.value })
                      }
                    />
                  </label>
                  <label className="block md:col-span-2">
                    <span className="text-xs text-muted">目标 goal</span>
                    <textarea
                      className="mt-1 min-h-20 w-full border border-line bg-white px-3 py-2"
                      value={editor.goal}
                      onChange={(event) =>
                        setEditor({ ...editor, goal: event.target.value })
                      }
                    />
                  </label>
                  <label className="block md:col-span-2">
                    <span className="text-xs text-muted">描述</span>
                    <textarea
                      className="mt-1 min-h-16 w-full border border-line bg-white px-3 py-2"
                      value={editor.description}
                      onChange={(event) =>
                        setEditor({ ...editor, description: event.target.value })
                      }
                    />
                  </label>
                  <label className="block">
                    <span className="text-xs text-muted">默认风险</span>
                    <select
                      className="mt-1 w-full border border-line bg-white px-3 py-2"
                      value={editor.risk_level}
                      onChange={(event) =>
                        setEditor({ ...editor, risk_level: event.target.value })
                      }
                    >
                      {RISK_OPTIONS.map((level) => (
                        <option key={level} value={level}>
                          {level}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="block">
                    <span className="text-xs text-muted">Runtime</span>
                    <select
                      className="mt-1 w-full border border-line bg-white px-3 py-2"
                      value={editor.runtime_id}
                      onChange={(event) =>
                        setEditor({
                          ...editor,
                          runtime_id: event.target.value,
                          draft_resource_id: "",
                        })
                      }
                    >
                      <option value="">未绑定</option>
                      {runtimes.map((runtime) => (
                        <option key={runtime.id} value={runtime.id}>
                          {runtime.name}（{runtime.provider} · {runtime.status}）
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="block md:col-span-2">
                    <span className="text-xs text-muted">
                      起草 Resource（客服等 runtime_draft 步骤用；可选）
                    </span>
                    <select
                      className="mt-1 w-full border border-line bg-white px-3 py-2"
                      value={editor.draft_resource_id}
                      disabled={!editor.runtime_id}
                      onChange={(event) =>
                        setEditor({ ...editor, draft_resource_id: event.target.value })
                      }
                    >
                      <option value="">不绑定（回退本地模板）</option>
                      {resources.map((resource) => (
                        <option key={resource.id} value={resource.id}>
                          {resource.name} · {resource.resource_type}/{resource.resource_id}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="block md:col-span-2">
                    <span className="text-xs text-muted">System Prompt</span>
                    <textarea
                      className="mt-1 min-h-24 w-full border border-line bg-white px-3 py-2 font-mono text-xs"
                      value={editor.system_prompt}
                      onChange={(event) =>
                        setEditor({ ...editor, system_prompt: event.target.value })
                      }
                      placeholder="写入 DeepSeek instructions；可与名称/角色/目标一并注入 LLM"
                    />
                    <p className="mt-1 text-xs text-muted">
                      会进入 LLM：System Prompt、名称、角色、目标。Runtime / 风险 / Resource 不进 prompt。
                    </p>
                  </label>
                </section>

                <section>
                  <div className="mb-2 font-medium">技能 Skills</div>
                  <p className="mb-2 text-xs text-muted">
                    下方是平台技能目录（共用）。勾选只绑定<strong>当前员工</strong>，不会让所有
                    AI 员工共用同一套能力；保存/发布后写入本 Agent 的 skill 绑定。
                  </p>
                  <div className="grid gap-2 md:grid-cols-2">
                    {skills.map((skill) => (
                      <label
                        key={skill.id}
                        className="flex cursor-pointer items-start gap-2 border border-line px-3 py-2"
                      >
                        <input
                          type="checkbox"
                          className="mt-1"
                          checked={editor.skill_ids.includes(skill.id)}
                          onChange={() =>
                            setEditor({
                              ...editor,
                              skill_ids: toggleId(editor.skill_ids, skill.id),
                            })
                          }
                        />
                        <span>
                          <span className="font-medium">{skill.name}</span>
                          <span className="mt-0.5 block text-xs text-muted">
                            {skill.code} · {skill.risk_level}
                          </span>
                        </span>
                      </label>
                    ))}
                  </div>
                </section>

                <section>
                  <div className="mb-2 font-medium">工具 Tools（勾选后进入本员工执行计划）</div>
                  <p className="mb-2 text-xs text-muted">
                    工具定义平台共用；是否启用看本员工勾选。客服/内容等场景请只勾与目标相关的
                    Tool，避免无关步骤进计划。
                  </p>
                  <div className="grid max-h-72 gap-2 overflow-y-auto md:grid-cols-2">
                    {tools.map((tool) => (
                      <label
                        key={tool.id}
                        className="flex cursor-pointer items-start gap-2 border border-line px-3 py-2"
                      >
                        <input
                          type="checkbox"
                          className="mt-1"
                          checked={editor.tool_ids.includes(tool.id)}
                          onChange={() =>
                            setEditor({
                              ...editor,
                              tool_ids: toggleId(editor.tool_ids, tool.id),
                            })
                          }
                        />
                        <span>
                          <span className="font-medium">{tool.name}</span>
                          <span className="mt-0.5 block text-xs text-muted">
                            {tool.code} · {tool.risk_level}
                            {tool.endpoint ? ` · ${tool.endpoint}` : ""}
                          </span>
                        </span>
                      </label>
                    ))}
                  </div>
                </section>

                {isCs ? (
                  <section className="space-y-3 border border-line p-3">
                    <div className="font-medium">客服执行计划（由绑定实时生成）</div>
                    <label className="flex items-center gap-2 text-sm">
                      <input
                        type="checkbox"
                        checked={editor.enable_runtime_draft}
                        onChange={(event) =>
                          setEditor({
                            ...editor,
                            enable_runtime_draft: event.target.checked,
                          })
                        }
                      />
                      启用起草步骤（Dify Runtime / 本地模板回退）
                    </label>
                    <ol className="space-y-1 text-sm">
                      {planPreview.map((step, index) => (
                        <li key={step.id} className="border border-line px-3 py-2">
                          <span className="text-muted">{index + 1}. </span>
                          {step.title}
                          <span className="ml-2 text-xs text-muted">
                            {step.type}
                            {step.tool_code ? ` · ${step.tool_code}` : ""}
                            {step.risk_level ? ` · ${step.risk_level}` : ""}
                          </span>
                        </li>
                      ))}
                      {!planPreview.length ? (
                        <li className="text-muted">勾选 Tool 后显示步骤预览</li>
                      ) : null}
                    </ol>
                  </section>
                ) : null}

                <section className="space-y-3 border border-dashed border-line p-3">
                  <div className="font-medium">登记新 Tool（HTTP）</div>
                  <p className="text-xs text-muted">
                    写入 tools 目录后可勾选绑定。类型 api：执行时 POST 到 endpoint，body 含
                    input/context。内置 PG 工具仍走代码路由。
                  </p>
                  <div className="grid gap-2 md:grid-cols-2">
                    <input
                      className="border border-line px-3 py-2"
                      placeholder="名称"
                      value={newTool.name}
                      onChange={(event) =>
                        setNewTool({ ...newTool, name: event.target.value })
                      }
                    />
                    <input
                      className="border border-line px-3 py-2 font-mono text-xs"
                      placeholder="code，如 my.lookup"
                      value={newTool.code}
                      onChange={(event) =>
                        setNewTool({ ...newTool, code: event.target.value })
                      }
                    />
                    <input
                      className="border border-line px-3 py-2 md:col-span-2"
                      placeholder="HTTP endpoint（可选）"
                      value={newTool.endpoint}
                      onChange={(event) =>
                        setNewTool({ ...newTool, endpoint: event.target.value })
                      }
                    />
                    <select
                      className="border border-line px-3 py-2"
                      value={newTool.risk_level}
                      onChange={(event) =>
                        setNewTool({ ...newTool, risk_level: event.target.value })
                      }
                    >
                      {RISK_OPTIONS.map((level) => (
                        <option key={level} value={level}>
                          {level}
                        </option>
                      ))}
                    </select>
                    <input
                      className="border border-line px-3 py-2"
                      placeholder="描述"
                      value={newTool.description}
                      onChange={(event) =>
                        setNewTool({ ...newTool, description: event.target.value })
                      }
                    />
                  </div>
                  <button
                    type="button"
                    disabled={creatingTool || !newTool.name.trim() || !newTool.code.trim()}
                    className="border border-line px-3 py-2 text-sm disabled:opacity-60"
                    onClick={() => {
                      void (async () => {
                        setCreatingTool(true);
                        setError(null);
                        try {
                          const created = await apiClient.post<Tool>("/tools", {
                            name: newTool.name.trim(),
                            code: newTool.code.trim(),
                            type: "api",
                            endpoint: newTool.endpoint.trim() || null,
                            risk_level: newTool.risk_level,
                            description: newTool.description.trim() || null,
                          });
                          setTools((prev) =>
                            [...prev, created].sort((a, b) => a.code.localeCompare(b.code)),
                          );
                          setEditor((prev) =>
                            prev
                              ? { ...prev, tool_ids: [...prev.tool_ids, created.id] }
                              : prev,
                          );
                          setNewTool({
                            name: "",
                            code: "",
                            endpoint: "",
                            risk_level: "R1",
                            description: "",
                          });
                          setMessage(`已登记 Tool ${created.code}，并勾选到当前员工`);
                        } catch (err) {
                          setError(err instanceof Error ? err.message : "创建 Tool 失败");
                        } finally {
                          setCreatingTool(false);
                        }
                      })();
                    }}
                  >
                    {creatingTool ? "创建中…" : "创建并勾选"}
                  </button>
                </section>

                <section>
                  <div className="mb-2 font-medium">知识空间</div>
                  <div className="grid gap-2 md:grid-cols-2">
                    {spaces.map((space) => (
                      <label
                        key={space.id}
                        className="flex cursor-pointer items-start gap-2 border border-line px-3 py-2"
                      >
                        <input
                          type="checkbox"
                          className="mt-1"
                          checked={editor.knowledge_space_ids.includes(space.id)}
                          onChange={() =>
                            setEditor({
                              ...editor,
                              knowledge_space_ids: toggleId(
                                editor.knowledge_space_ids,
                                space.id,
                              ),
                            })
                          }
                        />
                        <span>
                          <span className="font-medium">{space.name}</span>
                          <span className="mt-0.5 block text-xs text-muted">
                            {space.visibility} · 文档 {space.document_count}
                          </span>
                        </span>
                      </label>
                    ))}
                    {!spaces.length ? (
                      <p className="text-muted">暂无知识空间</p>
                    ) : null}
                  </div>
                </section>

                <div className="flex flex-wrap gap-3">
                  <button
                    type="button"
                    disabled={saving || !editor.name.trim() || !editor.goal.trim()}
                    className="border border-line px-4 py-2 disabled:opacity-60"
                    onClick={() => void saveConfig(false)}
                  >
                    {saving ? "保存中…" : "保存为草稿"}
                  </button>
                  <button
                    type="button"
                    disabled={saving || !editor.name.trim() || !editor.goal.trim()}
                    className="border border-ink bg-ink px-4 py-2 text-white disabled:opacity-60"
                    onClick={() => void saveConfig(true)}
                  >
                    {saving ? "保存中…" : "保存并发布"}
                  </button>
                  <button
                    type="button"
                    className="border border-line px-4 py-2 text-muted"
                    onClick={() => setEditor(editorFromAgent(agent))}
                  >
                    重置未保存修改
                  </button>
                  {canWrite && !isSystemProtectedAgent(agent.code) ? (
                    <button
                      type="button"
                      disabled={saving}
                      className="border border-line px-4 py-2 text-danger disabled:opacity-60"
                      onClick={() => {
                        const label = formatAgentName(agent);
                        if (
                          !window.confirm(
                            `确认删除「${label}」？删除后列表不再展示，历史任务仍保留。`,
                          )
                        ) {
                          return;
                        }
                        setSaving(true);
                        void apiClient
                          .delete(`/agents/${agent.id}`)
                          .then(() => {
                            router.push("/app/agents");
                          })
                          .catch((err: unknown) => {
                            setError(err instanceof Error ? err.message : "删除失败");
                          })
                          .finally(() => setSaving(false));
                      }}
                    >
                      删除 AI 员工
                    </button>
                  ) : null}
                </div>
              </div>
            ) : null}

            {tab === "概览" ? (
              <div className="space-y-5">
                <div className="grid gap-3 md:grid-cols-2">
                  <div>角色：{agent.role || "—"}</div>
                  <div>默认风险：{agent.risk_level}</div>
                  <div>
                    运行时：
                    {boundRuntime ? (
                      <Link href="/app/runtimes" className="text-primary">
                        {boundRuntime.name}（{boundRuntime.provider} · {boundRuntime.status}）
                      </Link>
                    ) : (
                      "未绑定"
                    )}
                  </div>
                  <div>
                    起草工作流：
                    {draftResource ? (
                      <span>
                        {draftResource.name}
                        <span className="text-muted">
                          {" "}
                          · {draftResource.resource_type}/{draftResource.resource_id}
                        </span>
                      </span>
                    ) : (
                      "未配置（起草将用本地模板）"
                    )}
                  </div>
                  <div>当前版本：v{agent.current_version ?? 1}</div>
                  <div>
                    技能 {boundSkills.length} · 工具 {boundTools.length} · 知识{" "}
                    {boundSpaces.length}
                  </div>
                  <div className="md:col-span-2">描述：{agent.description || "无"}</div>
                </div>
                {isCs ? (
                  <div>
                    <div className="mb-2 font-medium">执行链路（方案 B）</div>
                    <ol className="space-y-2">
                      {CS_FLOW.map((item, index) => (
                        <li key={item.step} className="border border-line px-3 py-2">
                          <span className="text-muted">{index + 1}. </span>
                          <span className="font-medium">{item.step}</span>
                          <div className="mt-1 text-xs text-muted">{item.via}</div>
                        </li>
                      ))}
                    </ol>
                  </div>
                ) : null}
                <button
                  type="button"
                  className="text-sm text-primary"
                  onClick={() => setTab("配置")}
                >
                  去「配置」Tab 编辑 →
                </button>
              </div>
            ) : null}

            {tab === "表现" ? (
              <div className="space-y-4">
                <div className="grid gap-3 md:grid-cols-4">
                  {[
                    { label: "任务数", value: String(tasks.length) },
                    { label: "完成", value: String(success) },
                    { label: "失败/取消", value: String(failed) },
                    { label: "成功率", value: `${rate}%` },
                  ].map((metric) => (
                    <div key={metric.label} className="border border-line bg-panel p-3">
                      <div className="text-xs text-muted">{metric.label}</div>
                      <div className="mt-1 text-xl font-semibold text-ink">{metric.value}</div>
                    </div>
                  ))}
                </div>
                <div className="grid gap-4 lg:grid-cols-2">
                  <section className="border border-line bg-panel p-4">
                    <div className="mb-3 flex items-center justify-between gap-2">
                      <h3 className="text-sm font-semibold text-ink">近期成功</h3>
                      <span className="text-xs text-muted">最多 8 条</span>
                    </div>
                    {renderTaskRows(successTasks, "暂无已完成任务")}
                  </section>
                  <section className="border border-line bg-panel p-4">
                    <div className="mb-3 flex items-center justify-between gap-2">
                      <h3 className="text-sm font-semibold text-ink">近期失败 / 取消</h3>
                      <span className="text-xs text-muted">最多 8 条</span>
                    </div>
                    {renderTaskRows(failedTasks, "暂无失败或取消任务")}
                  </section>
                </div>
                <button
                  type="button"
                  className="text-sm text-primary"
                  onClick={() => setTab("任务")}
                >
                  查看全部任务 →
                </button>
              </div>
            ) : null}

            {tab === "技能" ? (
              <div className="space-y-2">
                {boundSkills.map((skill) => (
                  <div key={skill.id} className="border border-line p-3">
                    <div className="font-medium">{skill.name}</div>
                    <div className="mt-1 text-xs text-muted">
                      {skill.code} · 风险 {skill.risk_level} · {skill.status}
                    </div>
                  </div>
                ))}
                {!boundSkills.length ? <p className="text-muted">未绑定技能</p> : null}
              </div>
            ) : null}

            {tab === "工具" ? (
              <div className="space-y-2">
                {boundTools.map((tool) => (
                  <div key={tool.id} className="border border-line p-3">
                    <div className="flex justify-between gap-2">
                      <div className="font-medium">{tool.name}</div>
                      <span className="text-xs text-muted">{tool.risk_level}</span>
                    </div>
                    <div className="mt-1 text-xs text-muted">{tool.code}</div>
                  </div>
                ))}
                {!boundTools.length ? <p className="text-muted">未绑定工具</p> : null}
              </div>
            ) : null}

            {tab === "知识" ? (
              <div className="space-y-2">
                {boundSpaces.map((space) => (
                  <div key={space.id} className="border border-line p-3">
                    <div className="font-medium">{space.name}</div>
                    <div className="mt-1 text-xs text-muted">可见性 {space.visibility}</div>
                  </div>
                ))}
                {!boundSpaces.length ? <p className="text-muted">未绑定知识空间</p> : null}
              </div>
            ) : null}

            {tab === "运行时" ? (
              <div className="space-y-4">
                <div className="border border-line p-3">
                  <div className="font-medium">绑定 Runtime</div>
                  {boundRuntime ? (
                    <>
                      <div className="mt-2">{boundRuntime.name}</div>
                      <div className="mt-1 text-xs text-muted">
                        {boundRuntime.provider} · {boundRuntime.status}
                      </div>
                      <Link href="/app/runtimes" className="mt-3 inline-block text-primary">
                        打开运行时页 →
                      </Link>
                    </>
                  ) : (
                    <p className="mt-2 text-muted">未绑定</p>
                  )}
                </div>
                <div className="border border-line p-3">
                  <div className="font-medium">起草 Resource</div>
                  {draftResource ? (
                    <div className="mt-2">
                      {draftResource.name} · {draftResource.resource_id}
                    </div>
                  ) : (
                    <p className="mt-2 text-muted">未配置</p>
                  )}
                </div>
              </div>
            ) : null}

            {tab === "任务" ? (
              <div className="space-y-2">
                {tasks.map((task) => (
                  <Link
                    key={task.id}
                    href={`/app/tasks/${task.id}`}
                    className="block border border-line p-3"
                  >
                    <div className="flex justify-between gap-3">
                      <span>{task.title}</span>
                      <StatusBadge status={task.status} />
                    </div>
                  </Link>
                ))}
                {!tasks.length ? <p className="text-muted">暂无任务</p> : null}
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

            {tab === "版本" ? (
              <div className="space-y-3">
                {(agent.versions || []).map((version) => (
                  <div key={version.id} className="border border-line p-3">
                    <div className="flex justify-between gap-2">
                      <span className="font-medium">v{version.version}</span>
                      <StatusBadge status={version.status} />
                    </div>
                    {version.system_prompt ? (
                      <pre className="mt-2 overflow-auto whitespace-pre-wrap bg-surface p-2 text-xs">
                        {version.system_prompt}
                      </pre>
                    ) : null}
                    {version.config && Object.keys(version.config).length ? (
                      <ul className="mt-2 list-inside list-disc text-xs">
                        {Object.entries(version.config).map(([key, value]) => (
                          <li key={key}>
                            {key}：{String(value)}
                          </li>
                        ))}
                      </ul>
                    ) : null}
                  </div>
                ))}
              </div>
            ) : null}
          </div>
        </>
      ) : null}
    </div>
  );
}
