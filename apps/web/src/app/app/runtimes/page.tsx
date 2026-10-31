"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { Runtime } from "@/lib/api/types-domain";

type HealthResult = {
  healthy: boolean;
  provider?: string;
  message?: string;
  endpoint?: string;
};

type ExecuteResult = {
  status: string;
  provider?: string | null;
  output?: Record<string, unknown>;
  error?: Record<string, unknown> | null;
  duration_ms?: number | null;
};

type Draft = {
  endpoint: string;
  api_key: string;
  inputs_json: string;
  user: string;
};

const DEFAULT_WORKFLOW_INPUTS = `{
  "query": "处理 ACME 500台 X100 询盘",
  "customer": "ACME",
  "product": "X100",
  "quantity": 500
}`;

const PROVIDER_HINT: Record<string, string> = {
  dify: "Docker API 用 http://host.docker.internal；本机 API 用 http://localhost",
  coze: "例如 https://api.coze.cn",
  n8n: "例如 https://n8n.example.com",
  langgraph: "例如 https://langgraph.example.com",
  custom: "Mock 使用 mock://runtime；其它填 HTTP Base URL",
};

function inputsStorageKey(runtimeId: string) {
  return `workos.runtime.inputs.${runtimeId}`;
}

/** 只取工作流业务回复：outputs.reply，或 outputs.text 内嵌 JSON 的 reply。 */
function extractWorkflowReply(output?: Record<string, unknown> | null): string | null {
  if (!output) return null;
  const outputs =
    output.outputs && typeof output.outputs === "object" && !Array.isArray(output.outputs)
      ? (output.outputs as Record<string, unknown>)
      : output;

  if (typeof outputs.reply === "string" && outputs.reply.trim()) {
    return outputs.reply.trim();
  }

  const text = outputs.text;
  if (typeof text === "string" && text.trim()) {
    try {
      const parsed = JSON.parse(text) as unknown;
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        const reply = (parsed as Record<string, unknown>).reply;
        if (typeof reply === "string" && reply.trim()) return reply.trim();
      }
    } catch {
      /* text 不是 JSON 时不当作 reply */
    }
  }
  return null;
}

function loadStoredInputs(runtimeId: string): string {
  if (typeof window === "undefined") return DEFAULT_WORKFLOW_INPUTS;
  try {
    return localStorage.getItem(inputsStorageKey(runtimeId)) || DEFAULT_WORKFLOW_INPUTS;
  } catch {
    return DEFAULT_WORKFLOW_INPUTS;
  }
}

function emptyDraft(runtime?: Runtime): Draft {
  return {
    endpoint: runtime?.endpoint ?? "",
    api_key: "",
    inputs_json: runtime ? loadStoredInputs(runtime.id) : DEFAULT_WORKFLOW_INPUTS,
    user: "allen",
  };
}

export default function RuntimesPage() {
  const { user, loading, refresh } = useAuthSession();
  const [runtimes, setRuntimes] = useState<Runtime[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [healthById, setHealthById] = useState<Record<string, HealthResult>>({});
  const [executeById, setExecuteById] = useState<Record<string, ExecuteResult>>({});
  const [busyId, setBusyId] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [paramsOpenId, setParamsOpenId] = useState<string | null>(null);
  const [drafts, setDrafts] = useState<Record<string, Draft>>({});

  async function loadRuntimes() {
    const data = await apiClient.get<Runtime[]>("/runtimes");
    setRuntimes(data);
    setDrafts((prev) => {
      const next = { ...prev };
      for (const item of data) {
        if (!next[item.id]) {
          next[item.id] = emptyDraft(item);
        } else {
          next[item.id] = {
            ...next[item.id],
            endpoint: next[item.id].endpoint || item.endpoint || "",
          };
        }
      }
      return next;
    });
  }

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    loadRuntimes()
      .then(() => {
        if (!cancelled) setError(null);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  function draftFor(runtime: Runtime): Draft {
    return drafts[runtime.id] ?? emptyDraft(runtime);
  }

  function patchDraft(runtimeId: string, partial: Partial<Draft>) {
    setDrafts((prev) => {
      const base = prev[runtimeId] ?? emptyDraft(runtimes.find((item) => item.id === runtimeId));
      return {
        ...prev,
        [runtimeId]: {
          ...base,
          ...partial,
        },
      };
    });
  }

  async function saveRuntime(runtime: Runtime) {
    const draft = draftFor(runtime);
    setBusyId(runtime.id);
    try {
      const body: { endpoint: string | null; api_key?: string } = {
        endpoint: draft.endpoint.trim() || null,
      };
      if (draft.api_key.trim()) {
        body.api_key = draft.api_key.trim();
      }
      const updated = await apiClient.put<Runtime>(`/runtimes/${runtime.id}`, body);
      setMessage(`已保存 ${updated.name}（${updated.status === "active" ? "已连接" : "未连接"}）`);
      setError(null);
      setEditingId(null);
      patchDraft(runtime.id, { api_key: "" });
      await loadRuntimes();
      const health = await apiClient.post<HealthResult>(`/runtimes/${runtime.id}/health`);
      setHealthById((prev) => ({ ...prev, [runtime.id]: health }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "保存失败");
    } finally {
      setBusyId(null);
    }
  }

  async function disconnectRuntime(runtime: Runtime) {
    setBusyId(runtime.id);
    try {
      await apiClient.put<Runtime>(`/runtimes/${runtime.id}`, {
        endpoint: null,
        api_key: "",
        status: "disconnected",
      });
      setMessage(`已断开 ${runtime.name}`);
      setError(null);
      setExecuteById((prev) => {
        const next = { ...prev };
        delete next[runtime.id];
        return next;
      });
      patchDraft(runtime.id, { endpoint: "", api_key: "" });
      await loadRuntimes();
    } catch (err) {
      setError(err instanceof Error ? err.message : "断开失败");
    } finally {
      setBusyId(null);
    }
  }

  async function checkHealth(runtimeId: string) {
    setBusyId(runtimeId);
    try {
      const result = await apiClient.post<HealthResult>(`/runtimes/${runtimeId}/health`);
      setHealthById((prev) => ({ ...prev, [runtimeId]: result }));
      setMessage(result.healthy ? "健康检查通过" : "健康检查未通过，请核对 Endpoint / API Key");
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "健康检查失败");
    } finally {
      setBusyId(null);
    }
  }

  function parseWorkflowInputs(runtime: Runtime): Record<string, unknown> | null {
    const draft = draftFor(runtime);
    const raw = draft.inputs_json.trim() || "{}";
    try {
      const parsed = JSON.parse(raw) as unknown;
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        setError("工作流参数必须是 JSON 对象，例如 {\"query\":\"...\"}");
        return null;
      }
      try {
        localStorage.setItem(inputsStorageKey(runtime.id), JSON.stringify(parsed, null, 2));
      } catch {
        /* ignore */
      }
      return parsed as Record<string, unknown>;
    } catch {
      setError("工作流参数 JSON 无法解析，请检查逗号与引号");
      return null;
    }
  }

  async function runExecute(runtime: Runtime) {
    setBusyId(runtime.id);
    try {
      const draft = draftFor(runtime);
      let payloadInput: Record<string, unknown>;

      if (runtime.provider === "dify" || (!runtime.code.includes("mock") && runtime.endpoint)) {
        const inputs = parseWorkflowInputs(runtime);
        if (!inputs) {
          setBusyId(null);
          return;
        }
        payloadInput = {
          inputs,
          user: draft.user.trim() || user?.username || "allen",
        };
      } else {
        payloadInput = {
          query: "处理 ACME 500台 X100 询盘",
          task_input: { source: "runtimes-page", test: true },
        };
      }

      const result = await apiClient.post<ExecuteResult>(`/runtimes/${runtime.id}/execute`, {
        input: payloadInput,
        context: {
          agent_code: "sales-agent",
          user_id: draft.user.trim() || user?.username || user?.id || "allen",
        },
      });
      setExecuteById((prev) => ({ ...prev, [runtime.id]: result }));
      if (result.status === "success") {
        setMessage(
          `${runtime.name} 试跑成功` +
            (result.duration_ms != null ? `（${result.duration_ms}ms）` : ""),
        );
        setError(null);
      } else {
        const detail =
          (result.error?.message as string) ||
          (result.error?.body as string) ||
          JSON.stringify(result.error || {});
        setError(`${runtime.name} 试跑失败：${detail}`);
        setMessage(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "试跑失败");
      setMessage(null);
    } finally {
      setBusyId(null);
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">运行时</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">运行时</h1>
        <p className="mt-1 text-sm text-muted">
          Dify 试跑会把下方 JSON 作为官方 curl 的
          <code className="mx-1">inputs</code>
          传给
          <code className="mx-1">/v1/workflows/run</code>
          。变量名需与 Dify 工作流「开始」节点一致。
        </p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {message ? <p className="text-sm text-muted">{message}</p> : null}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {runtimes.map((runtime) => {
          const health = healthById[runtime.id];
          const execute = executeById[runtime.id];
          const isMock = runtime.code === "mock-runtime";
          const editing = editingId === runtime.id;
          const paramsOpen = paramsOpenId === runtime.id || runtime.provider === "dify";
          const draft = draftFor(runtime);
          const canExecute =
            isMock || (Boolean(runtime.endpoint) && runtime.status === "active");
          return (
            <div key={runtime.id} className="border border-line bg-panel p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="font-semibold text-ink">{runtime.name}</div>
                  <div className="mt-1 text-xs text-muted">
                    {runtime.code} · {runtime.provider}
                  </div>
                </div>
                <StatusBadge status={runtime.status} />
              </div>
              <p className="mt-3 text-sm text-muted">
                {runtime.endpoint || "endpoint 未配置（Adapter 已就绪）"}
              </p>
              {runtime.has_api_key ? (
                <p className="mt-1 text-xs text-muted">API Key：已配置</p>
              ) : !isMock ? (
                <p className="mt-1 text-xs text-muted">API Key：未配置</p>
              ) : null}
              <div className="mt-3 flex flex-wrap gap-2 text-xs text-muted">
                {(runtime.capabilities || []).map((cap) => (
                  <span key={cap} className="border border-line px-2 py-0.5">
                    {cap}
                  </span>
                ))}
              </div>
              {health ? (
                <p className="mt-3 text-xs text-muted">
                  健康：{health.healthy ? "OK" : "不可用"}
                  {health.message ? ` — ${health.message}` : ""}
                </p>
              ) : null}

              {!isMock && paramsOpen ? (
                <div className="mt-3 space-y-2 border border-line bg-white p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-medium text-ink">工作流参数 inputs</span>
                    <button
                      type="button"
                      className="text-xs text-muted underline"
                      onClick={() =>
                        patchDraft(runtime.id, { inputs_json: DEFAULT_WORKFLOW_INPUTS })
                      }
                    >
                      恢复示例
                    </button>
                  </div>
                  <textarea
                    className="h-36 w-full border border-line bg-panel px-2 py-1.5 font-mono text-xs"
                    value={draft.inputs_json}
                    spellCheck={false}
                    onChange={(event) =>
                      patchDraft(runtime.id, { inputs_json: event.target.value })
                    }
                    placeholder='{"query":"..."}'
                  />
                  <label className="block text-xs">
                    <span className="text-muted">user（Dify 终端用户标识）</span>
                    <input
                      className="mt-1 w-full border border-line bg-panel px-2 py-1.5 text-xs"
                      value={draft.user}
                      onChange={(event) =>
                        patchDraft(runtime.id, { user: event.target.value })
                      }
                    />
                  </label>
                </div>
              ) : null}

              {execute ? (
                <div className="mt-3 border border-line bg-white p-3 text-xs">
                  <div className="font-medium text-ink">
                    试跑结果：{execute.status === "success" ? "成功" : "失败"}
                    {execute.duration_ms != null ? ` · ${execute.duration_ms}ms` : ""}
                    {execute.provider ? ` · ${execute.provider}` : ""}
                  </div>
                  {execute.status === "success" ? (
                    <p className="mt-2 whitespace-pre-wrap text-sm text-ink">
                      {extractWorkflowReply(execute.output) ?? "未找到 reply 字段"}
                    </p>
                  ) : (
                    <pre className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap text-danger">
                      {JSON.stringify(execute.error ?? {}, null, 2)}
                    </pre>
                  )}
                </div>
              ) : null}

              {editing ? (
                <div className="mt-4 space-y-3 border-t border-line pt-3">
                  <label className="block text-sm">
                    <span className="text-xs text-muted">Endpoint</span>
                    <input
                      className="mt-1 w-full border border-line bg-white px-3 py-2 text-sm"
                      placeholder={PROVIDER_HINT[runtime.provider] ?? "https://…"}
                      value={draft.endpoint}
                      onChange={(event) =>
                        patchDraft(runtime.id, { endpoint: event.target.value })
                      }
                    />
                  </label>
                  {!isMock ? (
                    <label className="block text-sm">
                      <span className="text-xs text-muted">
                        API Key{runtime.has_api_key ? "（留空则保留原 Key）" : ""}
                      </span>
                      <input
                        type="password"
                        className="mt-1 w-full border border-line bg-white px-3 py-2 text-sm"
                        placeholder={runtime.has_api_key ? "••••••••" : "粘贴 API Key"}
                        value={draft.api_key}
                        onChange={(event) =>
                          patchDraft(runtime.id, { api_key: event.target.value })
                        }
                        autoComplete="off"
                      />
                    </label>
                  ) : null}
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      className="border border-ink bg-ink px-3 py-1.5 text-xs text-white disabled:opacity-60"
                      disabled={busyId === runtime.id}
                      onClick={() => void saveRuntime(runtime)}
                    >
                      保存并检测
                    </button>
                    <button
                      type="button"
                      className="border border-line px-3 py-1.5 text-xs"
                      disabled={busyId === runtime.id}
                      onClick={() => {
                        setEditingId(null);
                        patchDraft(runtime.id, {
                          endpoint: runtime.endpoint ?? "",
                          api_key: "",
                        });
                      }}
                    >
                      取消
                    </button>
                  </div>
                </div>
              ) : null}

              <div className="mt-4 flex flex-wrap gap-2">
                {!isMock ? (
                  <button
                    type="button"
                    className="border border-ink bg-ink px-3 py-1.5 text-xs text-white disabled:opacity-60"
                    disabled={busyId === runtime.id}
                    onClick={() => {
                      setEditingId(runtime.id);
                      patchDraft(runtime.id, {
                        endpoint: runtime.endpoint ?? "",
                        api_key: "",
                      });
                    }}
                  >
                    {runtime.endpoint ? "编辑连接" : "配置接入"}
                  </button>
                ) : null}
                {!isMock && runtime.provider !== "dify" ? (
                  <button
                    type="button"
                    className="border border-line px-3 py-1.5 text-xs disabled:opacity-60"
                    disabled={busyId === runtime.id}
                    onClick={() =>
                      setParamsOpenId((prev) => (prev === runtime.id ? null : runtime.id))
                    }
                  >
                    {paramsOpenId === runtime.id ? "收起参数" : "填写参数"}
                  </button>
                ) : null}
                <button
                  type="button"
                  className="border border-line px-3 py-1.5 text-xs disabled:opacity-60"
                  disabled={busyId === runtime.id}
                  onClick={() => void checkHealth(runtime.id)}
                >
                  健康检查
                </button>
                <button
                  type="button"
                  className="border border-line bg-ink px-3 py-1.5 text-xs text-white disabled:opacity-60"
                  disabled={busyId === runtime.id || !canExecute}
                  onClick={() => void runExecute(runtime)}
                  title={
                    canExecute
                      ? "真实调用 Runtime execute"
                      : "请先配置并保存 Endpoint / API Key"
                  }
                >
                  {isMock
                    ? "试跑 Mock"
                    : runtime.provider === "dify"
                      ? "试跑工作流"
                      : "试跑执行"}
                </button>
                {!isMock && runtime.endpoint ? (
                  <button
                    type="button"
                    className="border border-line px-3 py-1.5 text-xs text-danger disabled:opacity-60"
                    disabled={busyId === runtime.id}
                    onClick={() => void disconnectRuntime(runtime)}
                  >
                    断开
                  </button>
                ) : null}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
