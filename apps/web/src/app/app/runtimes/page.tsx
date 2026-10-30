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

type Draft = {
  endpoint: string;
  api_key: string;
};

const PROVIDER_HINT: Record<string, string> = {
  dify: "填 Base URL，如 http://localhost（不要带 /v1/workflows/run）",
  coze: "例如 https://api.coze.cn",
  n8n: "例如 https://n8n.example.com",
  langgraph: "例如 https://langgraph.example.com",
  custom: "Mock 使用 mock://runtime；其它填 HTTP Base URL",
};

export default function RuntimesPage() {
  const { user, loading, refresh } = useAuthSession();
  const [runtimes, setRuntimes] = useState<Runtime[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [healthById, setHealthById] = useState<Record<string, HealthResult>>({});
  const [busyId, setBusyId] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [drafts, setDrafts] = useState<Record<string, Draft>>({});

  async function loadRuntimes() {
    const data = await apiClient.get<Runtime[]>("/runtimes");
    setRuntimes(data);
    setDrafts((prev) => {
      const next = { ...prev };
      for (const item of data) {
        if (!next[item.id]) {
          next[item.id] = { endpoint: item.endpoint ?? "", api_key: "" };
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
    return drafts[runtime.id] ?? { endpoint: runtime.endpoint ?? "", api_key: "" };
  }

  function patchDraft(runtimeId: string, partial: Partial<Draft>) {
    setDrafts((prev) => ({
      ...prev,
      [runtimeId]: {
        endpoint: prev[runtimeId]?.endpoint ?? "",
        api_key: prev[runtimeId]?.api_key ?? "",
        ...partial,
      },
    }));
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
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "健康检查失败");
    } finally {
      setBusyId(null);
    }
  }

  async function runMockExecute(runtimeId: string) {
    setBusyId(runtimeId);
    try {
      const result = await apiClient.post<{ status: string; output: { summary?: string } }>(
        `/runtimes/${runtimeId}/execute`,
        {
          input: { query: "处理 ACME 500台 X100 询盘" },
          context: { agent_code: "sales-agent" },
        },
      );
      setHealthById((prev) => ({
        ...prev,
        [runtimeId]: {
          healthy: result.status === "success",
          message: result.output?.summary ?? result.status,
        },
      }));
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "执行失败");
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
          在此填写 Endpoint / API Key 接入 Dify、Coze、n8n、LangGraph；再在 Agent Studio 绑定到 Agent。
        </p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {message ? <p className="text-sm text-muted">{message}</p> : null}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {runtimes.map((runtime) => {
          const health = healthById[runtime.id];
          const isMock = runtime.code === "mock-runtime";
          const editing = editingId === runtime.id;
          const draft = draftFor(runtime);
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
                <button
                  type="button"
                  className="border border-line px-3 py-1.5 text-xs disabled:opacity-60"
                  disabled={busyId === runtime.id}
                  onClick={() => void checkHealth(runtime.id)}
                >
                  健康检查
                </button>
                {isMock ? (
                  <button
                    type="button"
                    className="border border-line bg-ink px-3 py-1.5 text-xs text-white disabled:opacity-60"
                    disabled={busyId === runtime.id}
                    onClick={() => void runMockExecute(runtime.id)}
                  >
                    试跑 Mock
                  </button>
                ) : null}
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
