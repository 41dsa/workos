"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { ExecutionTimeline, type TimelineEvent } from "@/components/execution/timeline";
import { useAuthSession } from "@/hooks/use-auth-session";
import { useTaskEvents } from "@/hooks/use-task-events";
import { apiClient } from "@/lib/api/client";
import type { Agent, ObservabilityMetrics, Task, Trace } from "@/lib/api/types-domain";
import {
  formatApprovalActionTitle,
  formatApprovalGateSummary,
} from "@/lib/execution/approval-summary";
import { formatTaskResult } from "@/lib/execution/summarize-output";

type Approval = {
  id: string;
  task_id: string;
  status: string;
  action_type: string;
  reason: string;
  risk_level: string;
  proposed_action?: Record<string, unknown>;
  impact?: Record<string, unknown> | null;
};

export default function TaskDetailPage() {
  const params = useParams<{ id: string }>();
  const taskId = params.id;
  const { user, loading, refresh } = useAuthSession();
  const [task, setTask] = useState<Task | null>(null);
  const [agent, setAgent] = useState<Agent | null>(null);
  const [approval, setApproval] = useState<Approval | null>(null);
  const [trace, setTrace] = useState<Trace | null>(null);
  const [metrics, setMetrics] = useState<ObservabilityMetrics | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [timelineMode, setTimelineMode] = useState<"business" | "debug">("business");
  const { timeline, status, connected, setTimeline, setStatus } = useTaskEvents(taskId, Boolean(user));
  const refreshedForStatus = useRef<string | null>(null);

  const load = useCallback(async () => {
    const [taskData, timelineData, approvals, traces, metricsData] = await Promise.all([
      apiClient.get<Task>(`/tasks/${taskId}`),
      apiClient.get<TimelineEvent[]>(`/tasks/${taskId}/timeline`),
      apiClient.get<Approval[]>("/approvals?status=pending"),
      apiClient.get<Trace[]>("/observability/traces?limit=50"),
      apiClient.get<ObservabilityMetrics>("/observability/metrics"),
    ]);
    setTask(taskData);
    setTimeline(timelineData);
    setStatus(taskData.status);
    setApproval(approvals.find((item) => item.task_id === taskId) ?? null);
    setMetrics(metricsData);
    const matched = traces.find((item) => item.root_id === taskId) ?? null;
    if (matched) {
      setTrace(await apiClient.get<Trace>(`/observability/traces/${matched.id}`));
    }
    if (taskData.agent_id) {
      setAgent(await apiClient.get<Agent>(`/agents/${taskData.agent_id}`));
    }
  }, [taskId, setTimeline, setStatus]);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    load()
      .then(() => {
        if (!cancelled) setError(null);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user, load]);

  // SSE 只推状态/时间线；终态时补拉一次任务以拿到 tasks.output。
  useEffect(() => {
    if (!user || !status) return;
    if (status !== "COMPLETED" && status !== "FAILED" && status !== "CANCELLED") return;
    if (refreshedForStatus.current === status) return;
    refreshedForStatus.current = status;
    void load().catch(() => undefined);
  }, [user, status, load]);

  async function runAction(action: "pause" | "resume" | "retry" | "cancel") {
    setBusy(true);
    try {
      if (action === "retry") {
        refreshedForStatus.current = null;
        setStatus("RETRYING");
        setMessage("正在重试执行…");
      }
      const updated = await apiClient.post<Task>(`/tasks/${taskId}/${action}`);
      setTask(updated);
      setStatus(updated.status);
      await load();
      setError(null);
      if (action === "retry") {
        setMessage(`已重新执行（状态：${updated.status}）`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "操作失败");
      setMessage(null);
    } finally {
      setBusy(false);
    }
  }

  async function approve() {
    if (!approval) return;
    setBusy(true);
    try {
      await apiClient.post(`/approvals/${approval.id}/approve`, { comment: "同意发送" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "操作失败");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) return <LoginPanel onSuccess={() => void refresh()} />;
  if (!task && !error) return <p className="text-sm text-muted">加载任务…</p>;

  const displayStatus = status || task?.status || "—";
  const isTerminal =
    displayStatus === "COMPLETED" ||
    displayStatus === "FAILED" ||
    displayStatus === "CANCELLED";
  const waitingApproval = displayStatus === "WAITING_APPROVAL";
  const canPause =
    displayStatus === "RUNNING" || waitingApproval;
  // 「继续」= resume：仅暂停可恢复；待审批在上方审批区批准，不在此重复
  const canResume = displayStatus === "PAUSED";
  const canCancel = !isTerminal && displayStatus !== "—";
  // 与后端一致：失败 / 取消 / 已完成 可重试（重新开跑）
  const canRetry =
    displayStatus === "FAILED" ||
    displayStatus === "CANCELLED" ||
    displayStatus === "COMPLETED";
  const taskResult = formatTaskResult(task?.output ?? null);

  return (
    <div className="space-y-6">
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {message ? <p className="text-sm text-muted">{message}</p> : null}
      {task ? (
        <>
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <Link href="/app/tasks" className="text-sm text-primary">
                ← 我的任务
              </Link>
              <h1 className="mt-2 text-2xl font-semibold text-ink">{task.title}</h1>
              <p className="mt-1 text-sm text-muted">{task.description ?? "无描述"}</p>
              <div className="mt-3 flex flex-wrap gap-3 text-xs text-muted">
                <span>Agent {agent?.name || task.agent_id || "—"}</span>
                <span>风险 {task.risk_level || "—"}</span>
                <span>创建人 {task.user_id?.slice(0, 8) || "—"}</span>
                <span>SSE {connected ? "live" : "idle"}</span>
              </div>
              {isTerminal ? (
                <p className="mt-2 text-xs text-muted">
                  任务已结束（{displayStatus === "COMPLETED" ? "已完成" : displayStatus === "FAILED" ? "失败" : "已取消"}
                  ），不可暂停 / 继续 / 取消
                  {canRetry ? "；如需再跑可使用重试" : ""}。
                </p>
              ) : null}
            </div>
            <StatusBadge status={displayStatus} />
          </div>

          {taskResult ? (
            <section className="border border-line bg-panel p-4">
              <h2 className="font-medium text-ink">执行结果</h2>
              {taskResult.providerNote ? (
                <p className="mt-1 text-xs text-muted">{taskResult.providerNote}</p>
              ) : null}
              <p className="mt-2 whitespace-pre-wrap text-sm text-ink">
                {taskResult.answer || taskResult.summary}
              </p>
              {taskResult.metricsLines.length ? (
                <div className="mt-3 flex flex-wrap gap-3 text-xs text-muted">
                  {taskResult.metricsLines.map((line) => (
                    <span key={line}>{line}</span>
                  ))}
                </div>
              ) : null}
              {taskResult.recommendations.length ? (
                <ul className="mt-3 space-y-1 text-xs text-muted">
                  {taskResult.recommendations.map((item) => (
                    <li key={item}>· {item}</li>
                  ))}
                </ul>
              ) : null}
              {taskResult.sources.length ? (
                <div className="mt-3">
                  <div className="text-xs font-medium text-muted">来源</div>
                  <ul className="mt-1 space-y-1 text-xs text-muted">
                    {taskResult.sources.map((source, index) => (
                      <li key={`${source.title}-${index}`}>
                        <span className="text-ink">{source.title}</span>
                        {source.detail ? ` — ${source.detail}` : null}
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}
            </section>
          ) : displayStatus === "COMPLETED" ? (
            <section className="border border-line bg-panel p-4 text-sm text-muted">
              任务已完成，但尚未写入可展示的执行结果。可展开下方时间线查看步骤明细。
            </section>
          ) : null}

          {(task.status === "WAITING_APPROVAL" || displayStatus === "WAITING_APPROVAL") && approval ? (
            <div className="border border-line bg-panel p-4">
              <div className="font-medium">
                待审批：
                {formatApprovalActionTitle(approval.action_type, approval.proposed_action)}
              </div>
              <p className="mt-1 text-sm text-muted">
                {formatApprovalGateSummary(approval.risk_level)}
              </p>
              <div className="mt-3 flex gap-2">
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void approve()}
                  className="bg-primary px-4 py-2 text-sm text-white disabled:opacity-60"
                >
                  批准并继续执行
                </button>
                <Link href={`/app/approvals/${approval.id}`} className="border border-line px-4 py-2 text-sm">
                  审批详情
                </Link>
              </div>
            </div>
          ) : null}

          <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_280px]">
            <div className="border border-line bg-panel p-4">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <h2 className="font-medium">计划 / 执行时间线</h2>
                <div className="flex gap-1 text-xs">
                  <button
                    type="button"
                    className={`border px-2 py-1 ${timelineMode === "business" ? "border-ink bg-ink text-white" : "border-line"}`}
                    onClick={() => setTimelineMode("business")}
                  >
                    业务视图
                  </button>
                  <button
                    type="button"
                    className={`border px-2 py-1 ${timelineMode === "debug" ? "border-ink bg-ink text-white" : "border-line"}`}
                    onClick={() => setTimelineMode("debug")}
                  >
                    调试视图
                  </button>
                </div>
              </div>
              <ExecutionTimeline events={timeline} mode={timelineMode} />
            </div>
            <aside className="space-y-4">
              <div className="border border-line bg-panel p-4 text-sm">
                <h3 className="font-medium">任务上下文</h3>
                <div className="mt-2 space-y-1 text-muted">
                  {task.input?.query ? <div>请求：{String(task.input.query)}</div> : null}
                  {task.input?.customer ? <div>客户：{String(task.input.customer)}</div> : null}
                  {task.input?.product ? <div>产品：{String(task.input.product)}</div> : null}
                  {task.input?.quantity != null ? <div>数量：{String(task.input.quantity)}</div> : null}
                  {task.input?.supplier ? <div>供应商：{String(task.input.supplier)}</div> : null}
                  {!task.input || !Object.keys(task.input).length ? <div>暂无输入上下文</div> : null}
                </div>
              </div>
              <div className="border border-line bg-panel p-4 text-sm">
                <h3 className="font-medium">成本</h3>
                <div className="mt-2 text-muted">
                  Token {trace?.total_tokens ?? 0} · 费用 ${Number(trace?.total_cost ?? 0).toFixed(6)}
                </div>
                <div className="mt-1 text-xs text-muted">
                  按 LLM usage × DeepSeek 官方单价（无调用则为 0）
                </div>
                <div className="mt-1 text-xs text-muted">
                  平台均延迟 {metrics?.average_latency_ms ?? 0}ms
                </div>
              </div>
              <div className="border border-line bg-panel p-4 text-sm">
                <h3 className="font-medium">权限</h3>
                <p className="mt-2 text-muted">任务写 · 审批决策 · 业务对象读</p>
              </div>
            </aside>
          </div>

          <div className="flex flex-wrap gap-2">
            {canPause ? (
              <button
                type="button"
                disabled={busy}
                className="border border-line px-3 py-2 text-sm disabled:opacity-60"
                onClick={() => void runAction("pause")}
              >
                暂停
              </button>
            ) : null}
            {canResume ? (
              <button
                type="button"
                disabled={busy}
                className="border border-line px-3 py-2 text-sm disabled:opacity-60"
                onClick={() => void runAction("resume")}
              >
                继续
              </button>
            ) : null}
            {canRetry ? (
              <button
                type="button"
                disabled={busy}
                className="border border-line px-3 py-2 text-sm disabled:opacity-60"
                onClick={() => void runAction("retry")}
              >
                重试
              </button>
            ) : null}
            {canCancel ? (
              <button
                type="button"
                disabled={busy}
                className="border border-line px-3 py-2 text-sm disabled:opacity-60"
                onClick={() => void runAction("cancel")}
              >
                取消
              </button>
            ) : null}
          </div>
        </>
      ) : null}
    </div>
  );
}
