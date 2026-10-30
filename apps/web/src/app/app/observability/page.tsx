"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { ObservabilityMetrics, Trace } from "@/lib/api/types-domain";
import { toolDisplayTitle } from "@/lib/execution/summarize-output";

const SPAN_NAME_LABEL: Record<string, string> = {
  "Agent Router": "Agent 路由",
  Planner: "计划器",
};

const SPAN_TYPE_LABEL: Record<string, string> = {
  router: "路由",
  planner: "计划",
  tool: "工具",
  skill: "技能",
  reasoning: "推理",
  retrieval: "检索",
  approval: "审批",
  task: "任务",
};

const ROOT_TYPE_LABEL: Record<string, string> = {
  task: "任务",
  workflow: "工作流",
  agent: "Agent",
};

function formatSpanName(name: string): string {
  if (SPAN_NAME_LABEL[name]) return SPAN_NAME_LABEL[name];
  if (name.includes(".")) return toolDisplayTitle(name);
  return name;
}

function SpanTree({
  spans,
  depth = 0,
}: {
  spans: Trace["spans"];
  depth?: number;
}) {
  return (
    <ul className={depth === 0 ? "space-y-2" : "mt-2 space-y-2 border-l border-line pl-3"}>
      {spans.map((span) => (
        <li key={span.id}>
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <span className="font-medium text-ink">{formatSpanName(span.name)}</span>
            <span className="text-xs text-muted">
              {SPAN_TYPE_LABEL[span.span_type] || span.span_type}
            </span>
            <StatusBadge status={span.status} />
            <span className="text-xs text-muted">{span.duration_ms ?? 0} ms</span>
            <span className="text-xs text-muted">
              Token {span.tokens} · ${span.cost}
            </span>
          </div>
          {span.children?.length ? <SpanTree spans={span.children} depth={depth + 1} /> : null}
        </li>
      ))}
    </ul>
  );
}

export default function ObservabilityPage() {
  const { user, loading, refresh } = useAuthSession();
  const [metrics, setMetrics] = useState<ObservabilityMetrics | null>(null);
  const [traces, setTraces] = useState<Trace[]>([]);
  const [selected, setSelected] = useState<Trace | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    Promise.all([
      apiClient.get<ObservabilityMetrics>("/observability/metrics"),
      apiClient.get<Trace[]>("/observability/traces?limit=20"),
    ])
      .then(async ([metricsData, traceList]) => {
        if (cancelled) return;
        setMetrics(metricsData);
        setTraces(traceList);
        if (traceList[0]) {
          const detail = await apiClient.get<Trace>(`/observability/traces/${traceList[0].id}`);
          if (!cancelled) setSelected(detail);
        }
        setError(null);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  async function openTrace(id: string) {
    try {
      const detail = await apiClient.get<Trace>(`/observability/traces/${id}`);
      setSelected(detail);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载 Trace 失败");
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">监控与 Trace</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">监控与 Trace</h1>
        <p className="mt-1 text-sm text-muted">任务执行树、Token / 费用与平台指标。</p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}

      {metrics ? (
        <div className="grid gap-3 md:grid-cols-4">
          <div className="border border-line bg-panel p-4 text-sm">
            <div className="text-muted">任务数</div>
            <div className="mt-1 text-xl font-semibold">{metrics.task_count}</div>
          </div>
          <div className="border border-line bg-panel p-4 text-sm">
            <div className="text-muted">成功率</div>
            <div className="mt-1 text-xl font-semibold">
              {(metrics.task_success_rate * 100).toFixed(1)}%
            </div>
          </div>
          <div className="border border-line bg-panel p-4 text-sm">
            <div className="text-muted">Token 用量</div>
            <div className="mt-1 text-xl font-semibold">{metrics.total_tokens}</div>
          </div>
          <div className="border border-line bg-panel p-4 text-sm">
            <div className="text-muted">AI 费用</div>
            <div className="mt-1 text-xl font-semibold">${metrics.total_cost}</div>
          </div>
        </div>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="space-y-3">
          <h2 className="text-lg font-semibold">Trace 列表</h2>
          <div className="space-y-2">
            {traces.map((trace) => (
              <button
                key={trace.id}
                type="button"
                className={`w-full border p-3 text-left ${
                  selected?.id === trace.id ? "border-ink bg-panel" : "border-line bg-panel"
                }`}
                onClick={() => void openTrace(trace.id)}
              >
                <div className="flex items-center justify-between gap-3">
                  <div className="font-medium text-ink">{trace.name}</div>
                  <StatusBadge status={trace.status} />
                </div>
                <div className="mt-1 text-xs text-muted">
                  {ROOT_TYPE_LABEL[trace.root_type] || trace.root_type} ·{" "}
                  {trace.root_id.slice(0, 8)} · {trace.duration_ms ?? 0} ms · Token{" "}
                  {trace.total_tokens}
                </div>
              </button>
            ))}
          </div>
        </section>

        <section className="space-y-3">
          <h2 className="text-lg font-semibold">执行树</h2>
          {selected ? (
            <div className="border border-line bg-panel p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="font-semibold text-ink">{selected.name}</div>
                <StatusBadge status={selected.status} />
              </div>
              <div className="mt-2 text-xs text-muted">
                耗时 {selected.duration_ms ?? 0} ms · Token {selected.total_tokens} · 费用 $
                {selected.total_cost}
              </div>
              <div className="mt-4">
                <SpanTree spans={selected.spans || []} />
              </div>
            </div>
          ) : (
            <p className="text-sm text-muted">选择左侧 Trace 查看执行树。</p>
          )}
        </section>
      </div>
    </div>
  );
}
