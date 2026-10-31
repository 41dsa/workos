"use client";

import { useEffect, useMemo, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import { isDevToolPlaygroundEnabled } from "@/lib/dev-flags";
import type { Tool } from "@/lib/api/types-domain";

type DevTool = Tool & {
  sample_input?: Record<string, unknown>;
  is_customer_service?: boolean;
  input_schema?: Record<string, unknown>;
};

type ExecutePayload = {
  tool_code: string;
  input: Record<string, unknown>;
  result: Record<string, unknown>;
  duration_ms: number;
  actor?: string;
  local_only?: boolean;
};

export default function DevToolsPage() {
  const enabled = isDevToolPlaygroundEnabled();
  const { user, loading, refresh } = useAuthSession();
  const [tools, setTools] = useState<DevTool[]>([]);
  const [toolCode, setToolCode] = useState("");
  const [inputJson, setInputJson] = useState("{}");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<ExecutePayload | null>(null);

  const selected = useMemo(
    () => tools.find((item) => item.code === toolCode) || null,
    [tools, toolCode],
  );

  useEffect(() => {
    if (!enabled || !user) return;
    let cancelled = false;
    apiClient
      .get<DevTool[]>("/dev/tools")
      .then((data) => {
        if (cancelled) return;
        setTools(data);
        const preferred =
          data.find((item) => item.code === "query_order") ||
          data.find((item) => item.is_customer_service) ||
          data[0];
        if (preferred) {
          setToolCode(preferred.code);
          setInputJson(JSON.stringify(preferred.sample_input || {}, null, 2));
        }
        setError(null);
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "加载工具失败");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [enabled, user]);

  function onSelectTool(code: string) {
    setToolCode(code);
    const tool = tools.find((item) => item.code === code);
    setInputJson(JSON.stringify(tool?.sample_input || {}, null, 2));
    setResult(null);
    setError(null);
  }

  async function runTool() {
    setBusy(true);
    setError(null);
    try {
      const parsed = JSON.parse(inputJson || "{}") as Record<string, unknown>;
      const data = await apiClient.post<ExecutePayload>("/dev/tools/execute", {
        tool_code: toolCode,
        input: parsed,
      });
      setResult(data);
    } catch (err) {
      setResult(null);
      setError(err instanceof Error ? err.message : "试跑失败");
    } finally {
      setBusy(false);
    }
  }

  if (!enabled) {
    return (
      <div className="space-y-3">
        <h1 className="text-2xl font-semibold text-ink">工具试跑</h1>
        <p className="text-sm text-muted">
          此页面仅限本地/开发环境。请设置{" "}
          <code className="text-ink">NEXT_PUBLIC_ENABLE_DEV_TOOLS=true</code>，且 API 的{" "}
          <code className="text-ink">APP_ENV</code> 不为 production。
        </p>
      </div>
    );
  }

  if (loading) {
    return <p className="text-sm text-muted">加载中…</p>;
  }

  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold text-ink">工具试跑</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">工具试跑</h1>
        <p className="mt-1 text-sm text-muted">
          仅本地开发使用。调用链：Tool → Business Service → Repository → PostgreSQL（不直连数据库）。
        </p>
        <p className="mt-1 text-xs text-danger">请勿在生产环境开启本页。</p>
      </div>

      {error ? <p className="text-sm text-danger">{error}</p> : null}

      <div className="grid gap-4 xl:grid-cols-[280px_minmax(0,1fr)]">
        <aside className="space-y-2 border border-line bg-panel p-3">
          <div className="text-xs text-muted">可选工具</div>
          {tools.length === 0 ? (
            <p className="text-sm text-muted">暂无工具</p>
          ) : (
            tools.map((tool) => (
              <button
                key={tool.id}
                type="button"
                className={`w-full border px-3 py-2 text-left text-sm ${
                  toolCode === tool.code ? "border-ink bg-ink text-white" : "border-line bg-white"
                }`}
                onClick={() => onSelectTool(tool.code)}
              >
                <div className="font-medium">{tool.name}</div>
                <div
                  className={`text-xs ${toolCode === tool.code ? "text-white/70" : "text-muted"}`}
                >
                  {tool.code}
                  {tool.is_customer_service ? " · 客服" : ""}
                  {tool.risk_level ? ` · ${tool.risk_level}` : ""}
                </div>
              </button>
            ))
          )}
        </aside>

        <section className="space-y-3 border border-line bg-panel p-4">
          <div className="text-sm">
            <span className="text-muted">当前：</span>{" "}
            <span className="font-medium text-ink">{selected?.code || "—"}</span>
            {selected?.description ? (
              <p className="mt-1 text-xs text-muted">{selected.description}</p>
            ) : null}
          </div>

          <label className="block text-sm">
            <span className="text-xs text-muted">input（JSON）</span>
            <textarea
              className="mt-1 h-48 w-full border border-line bg-white px-3 py-2 font-mono text-xs"
              value={inputJson}
              spellCheck={false}
              onChange={(event) => setInputJson(event.target.value)}
            />
          </label>

          <button
            type="button"
            className="border border-ink bg-ink px-3 py-1.5 text-xs text-white disabled:opacity-60"
            disabled={busy || !toolCode}
            onClick={() => void runTool()}
          >
            {busy ? "执行中…" : "执行 Tool"}
          </button>

          {result ? (
            <div className="border border-line bg-white p-3 text-xs">
              <div className="font-medium text-ink">
                结果 · {result.tool_code} · {result.duration_ms}ms
              </div>
              <pre className="mt-2 max-h-[480px] overflow-auto whitespace-pre-wrap text-ink">
                {JSON.stringify(result.result, null, 2)}
              </pre>
            </div>
          ) : null}
        </section>
      </div>
    </div>
  );
}
