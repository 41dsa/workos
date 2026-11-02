"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { Toast, type ToastState } from "@/components/common/toast";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type {
  Runtime,
  RuntimeExecution,
  RuntimeResource,
} from "@/lib/api/types-domain";

const API_KEY_MASK = "••••••••••••••••";

type HealthResult = {
  healthy: boolean;
  provider?: string;
  message?: string;
  /** Configured URL as saved by the user. */
  endpoint?: string;
  /** Outbound URL after Docker localhost→host-gateway rewrite (if any). */
  request_url?: string;
};

type ExecuteResult = {
  execution_id?: string | null;
  status: string;
  provider?: string | null;
  output?: Record<string, unknown>;
  error?: Record<string, unknown> | null;
  provider_ref?: Record<string, unknown>;
  duration_ms?: number | null;
};

type ExecutionsPayload = {
  items: RuntimeExecution[];
  stats: {
    count: number;
    success_count: number;
    error_count: number;
    avg_latency_ms: number | null;
    last_status: string | null;
  };
};

type ConnectionDraft = {
  endpoint: string;
  api_key: string;
  model: string;
  config_json: string;
};

const DEEPSEEK_DEFAULT_MODEL = "deepseek-flash";

const SECTION_TABS = [
  "连接",
  "能力",
  "健康",
  "资源",
  "配置",
  "凭证",
  "测试",
  "观测",
] as const;

type SectionTab = (typeof SECTION_TABS)[number];

const DEFAULT_TEST_INPUTS = `{
  "query": "处理 ACME 500台 X100 询盘",
  "customer": "ACME",
  "product": "X100",
  "quantity": 500
}`;

const PROVIDER_HINT: Record<string, string> = {
  dify: "例如 http://你的主机/v1/workflows/run",
  deepseek:
    "https://api.deepseek.com（Responses API：POST /responses；密钥可写 .env 的 DEEPSEEK_API_KEY）",
  coze: "填写你的 Coze API 地址",
  n8n: "填写你的 n8n 地址",
  langgraph: "填写你的 LangGraph 地址",
  custom: "mock://runtime 或自定义地址",
};

function extractReplyFromOutputs(outputs: Record<string, unknown>): string | null {
  const preferredKeys = ["reply", "text", "answer", "result", "output", "message", "content"];
  for (const key of preferredKeys) {
    const value = outputs[key];
    if (typeof value === "string" && value.trim()) {
      const stripped = value.trim();
      if (key === "text") {
        try {
          const parsed = JSON.parse(stripped) as Record<string, unknown>;
          if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
            const nested = extractReplyFromOutputs(parsed);
            if (nested) return nested;
          }
        } catch {
          /* plain text from Dify end node */
        }
      }
      return stripped;
    }
  }
  for (const value of Object.values(outputs)) {
    if (typeof value === "string" && value.trim()) return value.trim();
    if (value && typeof value === "object" && !Array.isArray(value)) {
      const nested = extractReplyFromOutputs(value as Record<string, unknown>);
      if (nested) return nested;
    }
  }
  return null;
}

function extractReply(output?: Record<string, unknown> | null): string | null {
  if (!output) return null;
  if (typeof output.reply === "string" && output.reply.trim()) return output.reply.trim();
  const outputs =
    output.outputs && typeof output.outputs === "object" && !Array.isArray(output.outputs)
      ? (output.outputs as Record<string, unknown>)
      : null;
  if (outputs) {
    const fromOutputs = extractReplyFromOutputs(outputs);
    if (fromOutputs) return fromOutputs;
  }
  return null;
}

export default function RuntimesPage() {
  const { user, loading, refresh } = useAuthSession();
  const [runtimes, setRuntimes] = useState<Runtime[]>([]);
  const [selectedId, setSelectedId] = useState<string>("");
  const [tab, setTab] = useState<SectionTab>("连接");
  const [resources, setResources] = useState<RuntimeResource[]>([]);
  const [selectedResourceId, setSelectedResourceId] = useState<string>("");
  const [testInputs, setTestInputs] = useState(DEFAULT_TEST_INPUTS);
  const [testUser, setTestUser] = useState("allen");
  const [health, setHealth] = useState<HealthResult | null>(null);
  const [testResult, setTestResult] = useState<ExecuteResult | null>(null);
  const [executions, setExecutions] = useState<ExecutionsPayload | null>(null);
  const [draft, setDraft] = useState<ConnectionDraft>({
    endpoint: "",
    api_key: "",
    model: DEEPSEEK_DEFAULT_MODEL,
    config_json: "{}",
  });
  const [newResource, setNewResource] = useState({
    name: "",
    resource_type: "workflow",
    resource_id: "",
    api_key: "",
  });
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [toast, setToast] = useState<ToastState>(null);
  const [apiKeyEdited, setApiKeyEdited] = useState(false);
  const [busy, setBusy] = useState(false);

  const selected = runtimes.find((item) => item.id === selectedId) ?? null;
  const activeResources = resources.filter((item) => item.status === "active");

  async function loadRuntimes() {
    const data = await apiClient.get<Runtime[]>("/runtimes");
    setRuntimes(data);
    setSelectedId((prev) => prev || data.find((item) => item.code === "dify-runtime")?.id || data[0]?.id || "");
  }

  async function loadResources(runtimeId: string) {
    const data = await apiClient.get<RuntimeResource[]>(`/runtimes/${runtimeId}/resources`);
    setResources(data);
    setSelectedResourceId((prev) => {
      if (prev && data.some((item) => item.id === prev)) return prev;
      return data[0]?.id || "";
    });
  }

  async function loadExecutions(runtimeId: string) {
    const data = await apiClient.get<ExecutionsPayload>(`/runtimes/${runtimeId}/executions`);
    setExecutions(data);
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

  useEffect(() => {
    if (!selected) return;
    setDraft({
      endpoint: selected.endpoint ?? "",
      api_key: "",
      model:
        typeof selected.config?.model === "string" && selected.config.model.trim()
          ? selected.config.model.trim()
          : selected.provider === "deepseek"
            ? DEEPSEEK_DEFAULT_MODEL
            : "",
      config_json: JSON.stringify(selected.config ?? {}, null, 2),
    });
    setApiKeyEdited(false);
    setNewResource({
      name: "",
      resource_type: defaultResourceType(selected.provider),
      resource_id: "",
      api_key: "",
    });
    setHealth(null);
    setTestResult(null);
    void loadResources(selected.id).catch((err: Error) => setError(err.message));
    void loadExecutions(selected.id).catch(() => setExecutions(null));
  }, [selectedId]); // eslint-disable-line react-hooks/exhaustive-deps

  async function saveConnection() {
    if (!selected) return;
    setBusy(true);
    try {
      let config: Record<string, unknown> = {};
      try {
        config = JSON.parse(draft.config_json || "{}") as Record<string, unknown>;
      } catch {
        setError("配置 JSON 无法解析");
        setBusy(false);
        return;
      }
      if (selected.provider === "deepseek") {
        const modelName = draft.model.trim() || DEEPSEEK_DEFAULT_MODEL;
        config = { ...config, model: modelName };
      }
      const body: Record<string, unknown> = {
        endpoint: draft.endpoint.trim() || null,
        config,
      };
      const nextKey = draft.api_key.trim();
      if (nextKey && nextKey !== API_KEY_MASK) body.api_key = nextKey;
      await apiClient.put<Runtime>(`/runtimes/${selected.id}`, body);
      setMessage("连接与配置已保存");
      setError(null);
      setApiKeyEdited(false);
      setDraft((prev) => ({ ...prev, api_key: "" }));
      await loadRuntimes();
      const healthResult = await apiClient.post<HealthResult>(`/runtimes/${selected.id}/health`);
      setHealth(healthResult);
    } catch (err) {
      setError(err instanceof Error ? err.message : "保存失败");
    } finally {
      setBusy(false);
    }
  }

  async function saveCredentials() {
    if (!selected) return;
    setBusy(true);
    const nextKey = draft.api_key.trim();
    const isMaskedPlaceholder =
      !apiKeyEdited || !nextKey || nextKey === API_KEY_MASK;
    if (isMaskedPlaceholder && !selected.has_api_key) {
      setBusy(false);
      setToast({ tone: "error", message: "请先填写 API Key" });
      return;
    }
    if (isMaskedPlaceholder && selected.has_api_key) {
      setBusy(false);
      setToast({ tone: "info", message: "凭证未变更，已保留原有 API Key" });
      return;
    }
    try {
      await apiClient.put<Runtime>(`/runtimes/${selected.id}`, {
        api_key: nextKey,
      });
      setError(null);
      setMessage(null);
      setApiKeyEdited(false);
      setDraft((prev) => ({ ...prev, api_key: "" }));
      await loadRuntimes();
      setToast({ tone: "success", message: "凭证保存成功" });
    } catch (err) {
      const detail = err instanceof Error ? err.message : "凭证保存失败";
      setError(detail);
      setToast({ tone: "error", message: detail });
    } finally {
      setBusy(false);
    }
  }

  async function disconnect() {
    if (!selected) return;
    setBusy(true);
    try {
      await apiClient.put<Runtime>(`/runtimes/${selected.id}`, {
        endpoint: null,
        api_key: "",
        status: "disconnected",
      });
      setMessage("已断开连接");
      setDraft((prev) => ({ ...prev, endpoint: "", api_key: "" }));
      await loadRuntimes();
    } catch (err) {
      setError(err instanceof Error ? err.message : "断开失败");
    } finally {
      setBusy(false);
    }
  }

  async function checkHealth() {
    if (!selected) return;
    setBusy(true);
    try {
      const result = await apiClient.post<HealthResult>(`/runtimes/${selected.id}/health`);
      setHealth(result);
      setMessage(result.healthy ? "健康检查通过" : "健康检查未通过");
      setError(null);
      setTab("健康");
    } catch (err) {
      setError(err instanceof Error ? err.message : "健康检查失败");
    } finally {
      setBusy(false);
    }
  }

  function defaultResourceType(provider: string): string {
    if (provider === "dify" || provider === "n8n") return "workflow";
    if (provider === "deepseek") return "chat";
    if (provider === "coze") return "bot";
    if (provider === "langgraph") return "graph";
    return "custom";
  }

  async function createResource() {
    if (!selected) return;
    const name = newResource.name.trim();
    const resourceId = newResource.resource_id.trim();
    if (!name || !resourceId) {
      setError("请填写名称与 resource_id");
      return;
    }
    setBusy(true);
    try {
      const created = await apiClient.post<RuntimeResource>(
        `/runtimes/${selected.id}/resources`,
        {
          name,
          resource_type: newResource.resource_type || defaultResourceType(selected.provider),
          resource_id: resourceId,
          version: "1",
          api_key: newResource.api_key.trim() || undefined,
          metadata: {},
          status: "active",
        },
      );
      setMessage(`已登记资源：${created.name}`);
      setError(null);
      setNewResource({
        name: "",
        resource_type: defaultResourceType(selected.provider),
        resource_id: "",
        api_key: "",
      });
      await loadResources(selected.id);
      await loadRuntimes();
      setSelectedResourceId(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "登记资源失败");
    } finally {
      setBusy(false);
    }
  }

  async function setResourceStatus(resource: RuntimeResource, status: "active" | "inactive") {
    if (!selected) return;
    setBusy(true);
    try {
      await apiClient.put<RuntimeResource>(
        `/runtimes/${selected.id}/resources/${resource.id}`,
        { status },
      );
      setMessage(
        status === "active" ? `已启用资源：${resource.name}` : `已停用资源：${resource.name}`,
      );
      await loadResources(selected.id);
      await loadRuntimes();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : status === "active"
            ? "启用失败"
            : "停用失败",
      );
    } finally {
      setBusy(false);
    }
  }

  async function runRuntimeTest() {
    if (!selected) return;
    setBusy(true);
    try {
      let inputs: Record<string, unknown>;
      try {
        inputs = JSON.parse(testInputs || "{}") as Record<string, unknown>;
      } catch {
        setError("测试参数 JSON 无法解析");
        setBusy(false);
        return;
      }
      const body = {
        input: { inputs, user: testUser || user?.username || "allen" },
        context: { user_id: testUser || user?.username || "allen" },
        resource_id: selectedResourceId || undefined,
      };
      const path = selectedResourceId
        ? `/runtimes/${selected.id}/resources/${selectedResourceId}/test`
        : `/runtimes/${selected.id}/execute`;
      const result = await apiClient.post<ExecuteResult>(path, body);
      setTestResult(result);
      setTab("测试");
      if (result.status === "success") {
      setMessage("试跑成功");
      setError(null);
    } else {
      setError(`试跑失败：${JSON.stringify(result.error ?? {})}`);
    }
      await loadExecutions(selected.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "试跑失败");
    } finally {
      setBusy(false);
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

  const credentialInputValue =
    selected?.has_api_key && !apiKeyEdited ? API_KEY_MASK : draft.api_key;

  return (
    <div className="space-y-6">
      <Toast toast={toast} onClose={() => setToast(null)} />
      <div>
        <h1 className="text-2xl font-semibold text-ink">运行时</h1>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {message ? <p className="text-sm text-muted">{message}</p> : null}

      <div className="grid gap-4 xl:grid-cols-[280px_minmax(0,1fr)]">
        <aside className="space-y-2">
          {runtimes.map((runtime) => (
            <button
              key={runtime.id}
              type="button"
              className={`w-full border px-3 py-3 text-left ${
                selectedId === runtime.id ? "border-ink bg-ink text-white" : "border-line bg-panel"
              }`}
              onClick={() => setSelectedId(runtime.id)}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-medium">{runtime.name}</span>
                <StatusBadge status={runtime.status} />
              </div>
              <div
                className={`mt-1 text-xs ${
                  selectedId === runtime.id ? "text-white/70" : "text-muted"
                }`}
              >
                {runtime.provider} · 资源 {runtime.resource_count ?? 0}
              </div>
            </button>
          ))}
        </aside>

        <section className="border border-line bg-panel p-4">
          {!selected ? (
            <p className="text-sm text-muted">请选择 Runtime</p>
          ) : (
            <>
              <div className="mb-4 flex flex-wrap items-center gap-3">
                <h2 className="text-lg font-semibold text-ink">{selected.name}</h2>
                <StatusBadge status={selected.status} />
                <span className="text-xs text-muted">
                  {selected.code} · {selected.provider}
                </span>
              </div>

              <div className="mb-4 flex flex-wrap gap-1 border-b border-line pb-2">
                {SECTION_TABS.map((item) => (
                  <button
                    key={item}
                    type="button"
                    className={`px-3 py-1.5 text-sm ${
                      tab === item ? "bg-ink text-white" : "hover:bg-surface"
                    }`}
                    onClick={() => setTab(item)}
                  >
                    {item}
                  </button>
                ))}
              </div>

              {tab === "连接" ? (
                <div className="space-y-3 text-sm">
                  <label className="block">
                    <span className="text-xs text-muted">
                      {selected.provider === "dify" ? "Dify 工作流 API 地址" : "服务地址"}
                    </span>
                    <input
                      className="mt-1 w-full border border-line bg-white px-3 py-2"
                      placeholder={PROVIDER_HINT[selected.provider] ?? "https://…"}
                      value={draft.endpoint}
                      onChange={(event) =>
                        setDraft((prev) => ({ ...prev, endpoint: event.target.value }))
                      }
                    />
                  </label>
                  {selected.provider === "deepseek" ? (
                    <label className="block">
                      <span className="text-xs text-muted">Model</span>
                      <input
                        className="mt-1 w-full border border-line bg-white px-3 py-2"
                        placeholder={DEEPSEEK_DEFAULT_MODEL}
                        value={draft.model}
                        onChange={(event) => {
                          const modelName = event.target.value;
                          setDraft((prev) => {
                            let nextConfig = prev.config_json;
                            try {
                              const parsed = JSON.parse(prev.config_json || "{}") as Record<
                                string,
                                unknown
                              >;
                              parsed.model = modelName.trim() || DEEPSEEK_DEFAULT_MODEL;
                              nextConfig = JSON.stringify(parsed, null, 2);
                            } catch {
                              /* keep raw JSON if invalid; save will surface error */
                            }
                            return { ...prev, model: modelName, config_json: nextConfig };
                          });
                        }}
                      />
                      <span className="mt-1 block text-xs text-muted">
                        默认 {DEEPSEEK_DEFAULT_MODEL}；也可在「配置」JSON 的 model 字段修改
                      </span>
                    </label>
                  ) : null}
                  <p className="text-xs text-muted">
                    {selected.provider === "dify"
                      ? "填写完整工作流 API 地址（路径不改写）。若 API 跑在 Docker 内且地址为 localhost，出站时会映射到宿主机网关。"
                      : "请输入实际可访问的服务地址。"}
                  </p>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      className="border border-ink bg-ink px-3 py-1.5 text-xs text-white disabled:opacity-60"
                      disabled={busy}
                      onClick={() => void saveConnection()}
                    >
                      保存连接
                    </button>
                    <button
                      type="button"
                      className="border border-line px-3 py-1.5 text-xs disabled:opacity-60"
                      disabled={busy}
                      onClick={() => void checkHealth()}
                    >
                      健康检查
                    </button>
                    {selected.endpoint ? (
                      <button
                        type="button"
                        className="border border-line px-3 py-1.5 text-xs text-danger disabled:opacity-60"
                        disabled={busy}
                        onClick={() => void disconnect()}
                      >
                        断开
                      </button>
                    ) : null}
                  </div>
                </div>
              ) : null}

              {tab === "能力" ? (
                <div className="space-y-2 text-sm">
                  <div className="flex flex-wrap gap-2">
                    {(selected.capabilities || []).map((cap) => (
                      <span key={cap} className="border border-line px-2 py-1 text-xs">
                        {cap}
                      </span>
                    ))}
                  </div>
                </div>
              ) : null}

              {tab === "健康" ? (
                <div className="space-y-3 text-sm">
                  <button
                    type="button"
                    className="border border-line px-3 py-1.5 text-xs disabled:opacity-60"
                    disabled={busy}
                    onClick={() => void checkHealth()}
                  >
                    重新检查
                  </button>
                  {health ? (
                    <div className="space-y-1 text-muted">
                      <p>
                        {health.healthy ? "健康：OK" : "健康：不可用"}
                        {health.message ? ` — ${health.message}` : ""}
                      </p>
                      {health.endpoint ? <p>配置地址：{health.endpoint}</p> : null}
                      {health.request_url && health.request_url !== health.endpoint ? (
                        <p>实际出站：{health.request_url}</p>
                      ) : null}
                    </div>
                  ) : (
                    <p className="text-muted">尚未检查</p>
                  )}
                </div>
              ) : null}

              {tab === "资源" ? (
                <div className="space-y-4 text-sm">
                  <div className="space-y-2">
                    {resources.length === 0 ? (
                      <p className="text-muted">暂无资源</p>
                    ) : (
                      resources.map((resource) => (
                        <div
                          key={resource.id}
                          className={`border px-3 py-2 ${
                            selectedResourceId === resource.id
                              ? "border-ink bg-surface"
                              : "border-line bg-white"
                          }`}
                        >
                          <button
                            type="button"
                            className={`w-full text-left ${resource.status !== "active" ? "opacity-60" : ""}`}
                            onClick={() => setSelectedResourceId(resource.id)}
                          >
                            <div className="font-medium">{resource.name}</div>
                            <div className="text-xs text-muted">
                              {resource.resource_type} · {resource.resource_id}
                              {resource.version ? ` · v${resource.version}` : ""}
                              {" · "}
                              {resource.status === "active" ? "启用" : "停用"}
                              {" · "}
                              {resource.has_api_key ? "独立 Key 已配" : "使用 Runtime Key"}
                            </div>
                          </button>
                          {resource.status === "active" ? (
                            <button
                              type="button"
                              className="mt-2 text-xs text-danger underline"
                              disabled={busy}
                              onClick={() => void setResourceStatus(resource, "inactive")}
                            >
                              停用
                            </button>
                          ) : (
                            <button
                              type="button"
                              className="mt-2 text-xs font-medium text-ink underline"
                              disabled={busy}
                              onClick={() => void setResourceStatus(resource, "active")}
                            >
                              启用
                            </button>
                          )}
                        </div>
                      ))
                    )}
                  </div>

                  <div className="space-y-2 border border-line bg-white p-3">
                    <div className="font-medium text-ink">登记新资源</div>
                    <label className="block text-xs">
                      <span className="text-muted">名称</span>
                      <input
                        className="mt-1 w-full border border-line px-2 py-1.5"
                        placeholder="资源名称"
                        value={newResource.name}
                        onChange={(event) =>
                          setNewResource((prev) => ({ ...prev, name: event.target.value }))
                        }
                      />
                    </label>
                    <div className="grid gap-2 sm:grid-cols-2">
                      <label className="block text-xs">
                        <span className="text-muted">类型</span>
                        <select
                          className="mt-1 w-full border border-line px-2 py-1.5"
                          value={newResource.resource_type}
                          onChange={(event) =>
                            setNewResource((prev) => ({
                              ...prev,
                              resource_type: event.target.value,
                            }))
                          }
                        >
                          <option value="workflow">workflow</option>
                          <option value="bot">bot</option>
                          <option value="graph">graph</option>
                          <option value="agent">agent</option>
                          <option value="custom">custom</option>
                        </select>
                      </label>
                      <label className="block text-xs">
                        <span className="text-muted">外部 resource_id</span>
                        <input
                          className="mt-1 w-full border border-line px-2 py-1.5"
                          placeholder="resource_id"
                          value={newResource.resource_id}
                          onChange={(event) =>
                            setNewResource((prev) => ({
                              ...prev,
                              resource_id: event.target.value,
                            }))
                          }
                        />
                      </label>
                    </div>
                    <label className="block text-xs">
                      <span className="text-muted">API Key（可选）</span>
                      <input
                        type="password"
                        className="mt-1 w-full border border-line px-2 py-1.5"
                        autoComplete="off"
                        value={newResource.api_key}
                        onChange={(event) =>
                          setNewResource((prev) => ({ ...prev, api_key: event.target.value }))
                        }
                      />
                    </label>
                    <button
                      type="button"
                      className="border border-ink bg-ink px-3 py-1.5 text-xs text-white disabled:opacity-60"
                      disabled={busy}
                      onClick={() => void createResource()}
                    >
                      添加资源
                    </button>
                  </div>
                </div>
              ) : null}

              {tab === "配置" ? (
                <div className="space-y-3 text-sm">
                  {selected.provider === "deepseek" ? (
                    <label className="block">
                      <span className="text-xs text-muted">Model</span>
                      <input
                        className="mt-1 w-full border border-line bg-white px-3 py-2"
                        placeholder={DEEPSEEK_DEFAULT_MODEL}
                        value={draft.model}
                        onChange={(event) => {
                          const modelName = event.target.value;
                          setDraft((prev) => {
                            let nextConfig = prev.config_json;
                            try {
                              const parsed = JSON.parse(prev.config_json || "{}") as Record<
                                string,
                                unknown
                              >;
                              parsed.model = modelName.trim() || DEEPSEEK_DEFAULT_MODEL;
                              nextConfig = JSON.stringify(parsed, null, 2);
                            } catch {
                              /* keep raw JSON if invalid */
                            }
                            return { ...prev, model: modelName, config_json: nextConfig };
                          });
                        }}
                      />
                    </label>
                  ) : null}
                  <textarea
                    className="h-48 w-full border border-line bg-white px-3 py-2 font-mono text-xs"
                    value={draft.config_json}
                    spellCheck={false}
                    onChange={(event) => {
                      const raw = event.target.value;
                      setDraft((prev) => {
                        let modelName = prev.model;
                        try {
                          const parsed = JSON.parse(raw || "{}") as Record<string, unknown>;
                          if (typeof parsed.model === "string") {
                            modelName = parsed.model;
                          }
                        } catch {
                          /* ignore while typing invalid JSON */
                        }
                        return { ...prev, config_json: raw, model: modelName };
                      });
                    }}
                  />
                  <button
                    type="button"
                    className="border border-ink bg-ink px-3 py-1.5 text-xs text-white disabled:opacity-60"
                    disabled={busy}
                    onClick={() => void saveConnection()}
                  >
                    保存配置
                  </button>
                </div>
              ) : null}

              {tab === "凭证" ? (
                <div className="space-y-3 text-sm">
                  <p className="text-xs text-muted">
                    API Key：{selected.has_api_key ? "已配置" : "未配置"}
                  </p>
                  <label className="block">
                    <span className="text-xs text-muted">
                      {selected.has_api_key
                        ? "已保存凭证（密文显示；聚焦后可轮换）"
                        : "API Key"}
                    </span>
                    <input
                      type="password"
                      className="mt-1 w-full border border-line bg-white px-3 py-2 tracking-widest"
                      value={credentialInputValue}
                      autoComplete="off"
                      placeholder={selected.has_api_key ? undefined : "粘贴 API Key"}
                      onFocus={() => {
                        if (selected.has_api_key && !apiKeyEdited) {
                          setApiKeyEdited(true);
                          setDraft((prev) => ({ ...prev, api_key: "" }));
                        }
                      }}
                      onChange={(event) => {
                        setApiKeyEdited(true);
                        setDraft((prev) => ({ ...prev, api_key: event.target.value }));
                      }}
                    />
                  </label>
                  <button
                    type="button"
                    className="border border-ink bg-ink px-3 py-1.5 text-xs text-white disabled:opacity-60"
                    disabled={busy}
                    onClick={() => void saveCredentials()}
                  >
                    保存凭证
                  </button>
                </div>
              ) : null}

              {tab === "测试" ? (
                <div className="space-y-3 text-sm">
                  <label className="block">
                    <span className="text-xs text-muted">资源</span>
                    <select
                      className="mt-1 w-full border border-line bg-white px-3 py-2"
                      value={selectedResourceId}
                      onChange={(event) => setSelectedResourceId(event.target.value)}
                    >
                      {activeResources.map((resource) => (
                        <option key={resource.id} value={resource.id}>
                          {resource.name}（{resource.resource_type}/{resource.resource_id}）
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="block">
                    <span className="text-xs text-muted">inputs</span>
                    <textarea
                      className="mt-1 h-36 w-full border border-line bg-white px-3 py-2 font-mono text-xs"
                      value={testInputs}
                      spellCheck={false}
                      onChange={(event) => setTestInputs(event.target.value)}
                    />
                  </label>
                  <label className="block">
                    <span className="text-xs text-muted">user</span>
                    <input
                      className="mt-1 w-full border border-line bg-white px-3 py-2"
                      value={testUser}
                      onChange={(event) => setTestUser(event.target.value)}
                    />
                  </label>
                  <button
                    type="button"
                    className="border border-ink bg-ink px-3 py-1.5 text-xs text-white disabled:opacity-60"
                    disabled={busy || selected.status !== "active"}
                    onClick={() => void runRuntimeTest()}
                  >
                    试跑
                  </button>
                  {testResult ? (
                    <div className="border border-line bg-white p-3 text-xs">
                      <div className="font-medium text-ink">
                        {testResult.status === "success" ? "成功" : "失败"}
                        {testResult.duration_ms != null ? ` · ${testResult.duration_ms}ms` : ""}
                      </div>
                      {testResult.status === "success" ? (
                        <p className="mt-2 whitespace-pre-wrap text-sm text-ink">
                          {extractReply(testResult.output) ?? "（无 reply）"}
                        </p>
                      ) : (
                        <pre className="mt-2 whitespace-pre-wrap text-danger">
                          {JSON.stringify(testResult.error ?? {}, null, 2)}
                        </pre>
                      )}
                    </div>
                  ) : null}
                </div>
              ) : null}

              {tab === "观测" ? (
                <div className="space-y-3 text-sm">
                  <div className="flex flex-wrap gap-4 text-xs text-muted">
                    <span>执行次数：{executions?.stats.count ?? 0}</span>
                    <span>成功：{executions?.stats.success_count ?? 0}</span>
                    <span>失败：{executions?.stats.error_count ?? 0}</span>
                    <span>
                      平均延迟：
                      {executions?.stats.avg_latency_ms != null
                        ? `${executions.stats.avg_latency_ms}ms`
                        : "—"}
                    </span>
                  </div>
                  <button
                    type="button"
                    className="border border-line px-3 py-1.5 text-xs"
                    onClick={() => selected && void loadExecutions(selected.id)}
                  >
                    刷新
                  </button>
                  <div className="max-h-80 space-y-2 overflow-auto">
                    {(executions?.items || []).map((item) => (
                      <div key={item.id} className="border border-line bg-white px-3 py-2 text-xs">
                        <div className="flex flex-wrap gap-2">
                          <StatusBadge status={item.status} />
                          <span className="text-muted">{item.id.slice(0, 8)}</span>
                          {item.duration_ms != null ? <span>{item.duration_ms}ms</span> : null}
                        </div>
                        <p className="mt-1 text-ink">
                          {extractReply(item.output) ||
                            (item.error ? JSON.stringify(item.error) : "—")}
                        </p>
                      </div>
                    ))}
                    {!executions?.items?.length ? (
                      <p className="text-muted">暂无执行记录</p>
                    ) : null}
                  </div>
                </div>
              ) : null}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
