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

export default function RuntimesPage() {
  const { user, loading, refresh } = useAuthSession();
  const [runtimes, setRuntimes] = useState<Runtime[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [healthById, setHealthById] = useState<Record<string, HealthResult>>({});
  const [busyId, setBusyId] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    apiClient
      .get<Runtime[]>("/runtimes")
      .then((data) => {
        if (!cancelled) {
          setRuntimes(data);
          setError(null);
        }
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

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
          Runtime Gateway：Mock / Dify / Coze / n8n / LangGraph，业务代码禁止直连 Provider。
        </p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {runtimes.map((runtime) => {
          const health = healthById[runtime.id];
          const isMock = runtime.code === "mock-runtime";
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
              <div className="mt-4 flex flex-wrap gap-2">
                <button
                  type="button"
                  className="border border-line px-3 py-1.5 text-xs"
                  disabled={busyId === runtime.id}
                  onClick={() => void checkHealth(runtime.id)}
                >
                  健康检查
                </button>
                {isMock ? (
                  <button
                    type="button"
                    className="border border-line bg-ink px-3 py-1.5 text-xs text-white"
                    disabled={busyId === runtime.id}
                    onClick={() => void runMockExecute(runtime.id)}
                  >
                    试跑 Mock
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
