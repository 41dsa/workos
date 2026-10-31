"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import { toolDisplayTitle } from "@/lib/execution/summarize-output";
import { formatAgentName } from "@/lib/i18n/labels";

const SYSTEM_LABEL: Record<string, string> = {
  "mock-crm": "模拟 CRM",
  "mock-erp": "模拟 ERP",
  "mock-oa": "模拟 OA",
  knowledge: "知识库",
  "business-object": "业务对象",
  "cs-orders": "客服订单表",
  "cs-tickets": "客服工单表",
  "cs-logistics": "客服物流表",
  "web-search": "公开网页检索",
  "cs-customers": "客服客户表",
  "cs-tickets": "客服工单表",
  "content-drafts": "内容草稿表",
  "meeting-records": "会议纪要表",
};

const DEMO_CODE_LABEL: Record<string, string> = {
  "cs-complaint": "客服物流投诉",
  inquiry: "客户询盘",
  "supplier-risk": "供应链风险",
  "knowledge-qa": "知识问答",
  "ops-analytics": "运营数据分析",
  "competitor-research": "竞品市场研究",
  "content-draft": "内容运营成稿",
  "meeting-minutes": "会议纪要",
};

function formatSystems(systems: string[]): string {
  return systems.map((item) => SYSTEM_LABEL[item] || item).join("、");
}

function formatToolChain(toolCodes: string[]): string {
  const labels = toolCodes.map((code) => toolDisplayTitle(code));
  // 相邻重复步骤合并，避免演示结果刷屏
  return labels.filter((label, index) => index === 0 || label !== labels[index - 1]).join(" → ");
}

type DemoItem = {
  code: string;
  name: string;
  description: string;
  agent_code: string;
  systems: string[];
  prompt: string;
};

type DemoRunResult = {
  demo: DemoItem;
  status: string;
  task_id?: string | null;
  task_status?: string | null;
  approval_id?: string | null;
  workflow_run_id?: string | null;
  agent_code?: string;
  tool_codes?: string[];
  systems_touched?: string[];
  trace_id?: string | null;
  answer?: string | null;
  sources?: Array<{ document_name?: string; excerpt?: string; score?: number }>;
  metrics?: {
    orders?: { total_orders?: number };
    sales?: { total_amount?: number; currency?: string };
    tickets?: { open_like?: number };
    logistics?: { stalled_count?: number };
  };
  recommendations?: Array<string | { text?: string }>;
  next_steps?: string[];
  context_knowledge_hits?: number;
  context_business_objects?: number;
};

export default function DemosPage() {
  const { user, loading, refresh } = useAuthSession();
  const [demos, setDemos] = useState<DemoItem[]>([]);
  const [results, setResults] = useState<Record<string, DemoRunResult>>({});
  const [error, setError] = useState<string | null>(null);
  const [busyCode, setBusyCode] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    apiClient
      .get<DemoItem[]>("/demos")
      .then((data) => {
        if (!cancelled) {
          setDemos(data);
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

  async function runDemo(code: string, autoApprove: boolean) {
    setBusyCode(code);
    try {
      const result = await apiClient.post<DemoRunResult>(`/demos/${code}/run`, {
        auto_approve: autoApprove,
      });
      setResults((prev) => ({ ...prev, [code]: result }));
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo 执行失败");
    } finally {
      setBusyCode(null);
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold text-ink">业务演示</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <section className="border border-line bg-panel p-6">
        <div className="text-sm text-muted">端到端业务验收</div>
        <h1 className="mt-2 text-3xl font-semibold text-ink">企业业务演示</h1>
        <p className="mt-2 max-w-3xl text-sm text-muted">
          当前主推：客服、知识、数据、研究、内容、会议六场景。询盘与供应链 Demo 已隐藏保留。
        </p>
      </section>

      {error ? <p className="text-sm text-danger">{error}</p> : null}

      <div className="grid gap-4 lg:grid-cols-3">
        {demos.map((demo) => {
          const result = results[demo.code];
          const busy = busyCode === demo.code;
          return (
            <article key={demo.code} className="flex flex-col border border-line bg-panel p-5">
              <div className="text-xs tracking-wide text-muted">
                {DEMO_CODE_LABEL[demo.code] || demo.code}
              </div>
              <h2 className="mt-2 text-xl font-semibold text-ink">{demo.name}</h2>
              <p className="mt-2 flex-1 text-sm text-muted">{demo.description}</p>
              <div className="mt-3 text-xs text-muted">
                数字员工：{formatAgentName({ code: demo.agent_code })} · 系统：
                {formatSystems(demo.systems)}
              </div>
              <div className="mt-2 rounded border border-line bg-white/40 px-3 py-2 text-sm text-ink">
                {demo.prompt}
              </div>
              <div className="mt-4 flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={busy}
                  className="border border-ink bg-ink px-3 py-2 text-sm text-white disabled:opacity-50"
                  onClick={() =>
                    void runDemo(
                      demo.code,
                      demo.code === "inquiry"
                        || demo.code === "cs-complaint"
                        || demo.code === "content-draft",
                    )
                  }
                >
                  {busy
                    ? "执行中…"
                    : demo.code === "inquiry"
                        || demo.code === "cs-complaint"
                        || demo.code === "content-draft"
                      ? "一键跑完（含审批）"
                      : "启动 Demo"}
                </button>
                {demo.code === "inquiry"
                || demo.code === "cs-complaint"
                || demo.code === "content-draft" ? (
                  <button
                    type="button"
                    disabled={busy}
                    className="border border-line px-3 py-2 text-sm disabled:opacity-50"
                    onClick={() => void runDemo(demo.code, false)}
                  >
                    跑到待审批
                  </button>
                ) : null}
              </div>

              {result ? (
                <div className="mt-4 space-y-2 border-t border-line pt-4 text-sm">
                  <div className="flex items-center gap-2">
                    <span className="text-muted">结果</span>
                    <StatusBadge status={result.task_status || result.status} />
                  </div>
                  {result.tool_codes?.length ? (
                    <div className="text-xs text-muted">
                      执行步骤：{formatToolChain(result.tool_codes)}
                    </div>
                  ) : null}
                  {result.answer ? <p className="text-ink">{result.answer}</p> : null}
                  {result.metrics ? (
                    <div className="grid grid-cols-2 gap-2 text-xs text-muted">
                      <span>订单 {result.metrics.orders?.total_orders ?? "—"}</span>
                      <span>
                        销售 {result.metrics.sales?.total_amount ?? "—"}{" "}
                        {result.metrics.sales?.currency || "CNY"}
                      </span>
                      <span>待处理工单 {result.metrics.tickets?.open_like ?? "—"}</span>
                      <span>物流滞留 {result.metrics.logistics?.stalled_count ?? "—"}</span>
                    </div>
                  ) : null}
                  {result.recommendations?.length ? (
                    <ul className="space-y-1 text-xs text-muted">
                      {result.recommendations.map((item, index) => (
                        <li key={index}>
                          · {typeof item === "string" ? item : item.text || JSON.stringify(item)}
                        </li>
                      ))}
                    </ul>
                  ) : null}
                  {result.sources?.length ? (
                    <ul className="space-y-1 text-xs text-muted">
                      {result.sources.map((source, index) => (
                        <li key={`${source.document_name}-${index}`}>
                          {source.document_name}: {source.excerpt}
                        </li>
                      ))}
                    </ul>
                  ) : null}
                  <div className="flex flex-wrap gap-2 pt-1">
                    {result.task_id ? (
                      <Link href={`/app/tasks/${result.task_id}`} className="text-primary">
                        查看任务
                      </Link>
                    ) : null}
                    {result.approval_id ? (
                      <Link href={`/app/approvals/${result.approval_id}`} className="text-primary">
                        查看审批
                      </Link>
                    ) : null}
                    {result.trace_id ? (
                      <Link href="/app/observability" className="text-primary">
                        查看 Trace
                      </Link>
                    ) : null}
                    {result.workflow_run_id ? (
                      <Link href="/app/automation/workflows" className="text-primary">
                        查看工作流
                      </Link>
                    ) : null}
                  </div>
                </div>
              ) : null}
            </article>
          );
        })}
      </div>
    </div>
  );
}
