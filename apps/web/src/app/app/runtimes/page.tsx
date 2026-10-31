"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type {
  Runtime,
  RuntimeExecution,
  RuntimeResource,
} from "@/lib/api/types-domain";

type HealthResult = {
  healthy: boolean;
  provider?: string;
  message?: string;
  endpoint?: string;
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
  config_json: string;
};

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
  dify: "Docker：http://host.docker.internal ；本机：http://localhost",
  coze: "例如 https://api.coze.cn",
  n8n: "例如 https://n8n.example.com",
  langgraph: "例如 https://langgraph.example.com",
  custom: "Mock：mock://runtime",
};

function extractReply(output?: Record<string, unknown> | null): string | null {
  if (!output) return null;
  if (typeof output.reply === "string" && output.reply.trim()) return output.reply.trim();
  const outputs =
    output.outputs && typeof output.outputs === "object" && !Array.isArray(output.outputs)
      ? (output.outputs as Record<string, unknown>)
      : null;
  if (outputs && typeof outputs.reply === "string") return outputs.reply.trim();
  if (outputs && typeof outputs.text === "string") {
    try {
      const parsed = JSON.parse(outputs.text) as { reply?: string };
      if (parsed?.reply) return parsed.reply.trim();
    } catch {
      /* ignore */
    }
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
    config_json: "{}",
  });
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const selected = runtimes.find((item) => item.id === selectedId) ?? null;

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
      config_json: JSON.stringify(selected.config ?? {}, null, 2),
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
      const body: Record<string, unknown> = {
        endpoint: draft.endpoint.trim() || null,
        config,
      };
      if (draft.api_key.trim()) body.api_key = draft.api_key.trim();
      await apiClient.put<Runtime>(`/runtimes/${selected.id}`, body);
      setMessage("连接与配置已保存");
      setError(null);
      await loadRuntimes();
      const healthResult = await apiClient.post<HealthResult>(`/runtimes/${selected.id}/health`);
      setHealth(healthResult);
    } catch (err) {
      setError(err instanceof Error ? err.message : "保存失败");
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
        setMessage(`Runtime Test 成功 · execution_id=${result.execution_id ?? "—"}`);
        setError(null);
      } else {
        setError(`Runtime Test 失败：${JSON.stringify(result.error ?? {})}`);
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

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">运行时</h1>
        <p className="mt-1 text-sm text-muted">
          Runtime ≠ Workflow。此处管理 Dify / Coze / n8n / LangGraph 的连接、能力、资源与 Runtime
          Test；不编辑厂商工作流图。
        </p>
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
                  <p className="text-muted">Connection：Endpoint 与连通状态。</p>
                  <label className="block">
                    <span className="text-xs text-muted">Endpoint</span>
                    <input
                      className="mt-1 w-full border border-line bg-white px-3 py-2"
                      placeholder={PROVIDER_HINT[selected.provider] ?? "https://…"}
                      value={draft.endpoint}
                      onChange={(event) =>
                        setDraft((prev) => ({ ...prev, endpoint: event.target.value }))
                      }
                    />
                  </label>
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
                  <p className="text-muted">Capabilities（只读，来自 Runtime 注册）。</p>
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
                    <p className="text-muted">
                      {health.healthy ? "健康：OK" : "健康：不可用"}
                      {health.message ? ` — ${health.message}` : ""}
                      {health.endpoint ? ` · ${health.endpoint}` : ""}
                    </p>
                  ) : (
                    <p className="text-muted">尚未检查</p>
                  )}
                </div>
              ) : null}

              {tab === "资源" ? (
                <div className="space-y-3 text-sm">
                  <p className="text-muted">
                    Runtime Resources（如 Dify Workflow A/B/C）。此处只做登记与选择，不编辑工作流图。
                  </p>
                  {resources.length === 0 ? (
                    <p className="text-muted">暂无资源，请先 Seed 或通过 API 创建。</p>
                  ) : (
                    <div className="space-y-2">
                      {resources.map((resource) => (
                        <button
                          key={resource.id}
                          type="button"
                          className={`block w-full border px-3 py-2 text-left ${
                            selectedResourceId === resource.id
                              ? "border-ink bg-surface"
                              : "border-line bg-white"
                          }`}
                          onClick={() => setSelectedResourceId(resource.id)}
                        >
                          <div className="font-medium">{resource.name}</div>
                          <div className="text-xs text-muted">
                            {resource.resource_type} · {resource.resource_id}
                            {resource.version ? ` · v${resource.version}` : ""}
                          </div>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              ) : null}

              {tab === "配置" ? (
                <div className="space-y-3 text-sm">
                  <p className="text-muted">
                    Provider-specific configuration（JSON，存 runtimes.config，非主表硬编码字段）。
                    Dify: streaming；Coze: bot_id / user_id；LangGraph: graph_id / assistant_id。
                  </p>
                  <textarea
                    className="h-48 w-full border border-line bg-white px-3 py-2 font-mono text-xs"
                    value={draft.config_json}
                    spellCheck={false}
                    onChange={(event) =>
                      setDraft((prev) => ({ ...prev, config_json: event.target.value }))
                    }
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
                  <p className="text-muted">
                    Credentials：只存 secret reference（auth_config），页面不回显明文。
                  </p>
                  <p className="text-xs text-muted">
                    API Key：{selected.has_api_key ? "已配置" : "未配置"}
                  </p>
                  <label className="block">
                    <span className="text-xs text-muted">
                      {selected.has_api_key ? "轮换 API Key（留空保留）" : "API Key"}
                    </span>
                    <input
                      type="password"
                      className="mt-1 w-full border border-line bg-white px-3 py-2"
                      value={draft.api_key}
                      autoComplete="off"
                      onChange={(event) =>
                        setDraft((prev) => ({ ...prev, api_key: event.target.value }))
                      }
                    />
                  </label>
                  <button
                    type="button"
                    className="border border-ink bg-ink px-3 py-1.5 text-xs text-white disabled:opacity-60"
                    disabled={busy}
                    onClick={() => void saveConnection()}
                  >
                    保存凭证
                  </button>
                </div>
              ) : null}

              {tab === "测试" ? (
                <div className="space-y-3 text-sm">
                  <p className="text-muted">
                    Runtime Test：对选定 Resource 发起一次受控执行（经 Runtime Gateway / Adapter），不是
                    Workflow 编辑器。
                  </p>
                  <label className="block">
                    <span className="text-xs text-muted">Resource</span>
                    <select
                      className="mt-1 w-full border border-line bg-white px-3 py-2"
                      value={selectedResourceId}
                      onChange={(event) => setSelectedResourceId(event.target.value)}
                    >
                      {resources.map((resource) => (
                        <option key={resource.id} value={resource.id}>
                          {resource.name}（{resource.resource_type}/{resource.resource_id}）
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="block">
                    <span className="text-xs text-muted">inputs（对齐 Dify curl inputs）</span>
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
                    运行 Runtime Test
                  </button>
                  {testResult ? (
                    <div className="border border-line bg-white p-3 text-xs">
                      <div className="font-medium text-ink">
                        {testResult.status === "success" ? "成功" : "失败"}
                        {testResult.duration_ms != null ? ` · ${testResult.duration_ms}ms` : ""}
                        {testResult.execution_id
                          ? ` · WorkOS execution_id=${testResult.execution_id}`
                          : ""}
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
                      {testResult.provider_ref &&
                      Object.keys(testResult.provider_ref).length > 0 ? (
                        <p className="mt-2 text-muted">
                          provider_ref（非 WorkOS task_id）：{" "}
                          {JSON.stringify(testResult.provider_ref)}
                        </p>
                      ) : null}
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
                        {item.provider_ref && Object.keys(item.provider_ref).length > 0 ? (
                          <p className="mt-1 text-muted">
                            provider_ref: {JSON.stringify(item.provider_ref)}
                          </p>
                        ) : null}
                      </div>
                    ))}
                    {!executions?.items?.length ? (
                      <p className="text-muted">暂无 Runtime Execution 记录</p>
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
