"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge, formatStatusLabel } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { EnterpriseEvent, EventSubscription, Workflow } from "@/lib/api/types-domain";

const EVENT_TYPE_LABEL: Record<string, string> = {
  "erp.supplier.delayed": "ERP 供应商延期",
};

const SOURCE_LABEL: Record<string, string> = {
  "mock-erp": "模拟 ERP",
  "mock-crm": "模拟 CRM",
  "mock-oa": "模拟 OA",
};

const TRIGGER_LABEL: Record<string, string> = {
  event: "事件触发",
  manual: "手动触发",
  schedule: "定时触发",
};

const SUBJECT_LABEL: Record<string, string> = {
  supplier: "供应商",
  customer: "客户",
  order: "订单",
  product: "产品",
};

const DISPATCH_ACTION_LABEL: Record<string, string> = {
  workflow_run: "启动工作流",
  agent_task: "创建 Agent 任务",
  noop: "无匹配动作",
};

function EventPayloadSummary({ payload }: { payload: Record<string, unknown> }) {
  const [openRaw, setOpenRaw] = useState(false);
  const lines: string[] = [];
  if (payload.supplier) lines.push(`供应商：${String(payload.supplier)}`);
  if (payload.delay_days != null) lines.push(`延期：${String(payload.delay_days)} 天`);
  if (payload.product) lines.push(`产品：${String(payload.product)}`);
  if (payload.reason) lines.push(`原因：${String(payload.reason)}`);
  if (Array.isArray(payload.impacted_orders) && payload.impacted_orders.length) {
    lines.push(`影响订单：${payload.impacted_orders.map(String).join("、")}`);
  }
  if (!lines.length) lines.push("暂无业务摘要");

  return (
    <div className="mt-3 space-y-2">
      <ul className="space-y-1 text-sm text-ink">
        {lines.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
      <button type="button" className="text-xs text-primary" onClick={() => setOpenRaw((v) => !v)}>
        {openRaw ? "收起原始数据" : "查看原始数据（调试）"}
      </button>
      {openRaw ? (
        <pre className="max-h-48 overflow-auto rounded border border-line bg-white p-2 text-xs text-muted">
          {JSON.stringify(payload, null, 2)}
        </pre>
      ) : null}
    </div>
  );
}

export default function AutomationPage() {
  const { user, loading, refresh } = useAuthSession();
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [events, setEvents] = useState<EnterpriseEvent[]>([]);
  const [subscriptions, setSubscriptions] = useState<EventSubscription[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    const [wf, ev, sub] = await Promise.all([
      apiClient.get<Workflow[]>("/workflows"),
      apiClient.get<EnterpriseEvent[]>("/events"),
      apiClient.get<EventSubscription[]>("/event-subscriptions"),
    ]);
    setWorkflows(wf);
    setEvents(ev);
    setSubscriptions(sub);
  }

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
  }, [user]);

  async function publishSupplierDelay() {
    setBusy(true);
    try {
      const result = await apiClient.post<{
        event: EnterpriseEvent;
        dispatches: Array<{ action: string; status?: string; workflow_run_id?: string }>;
      }>("/events", {
        type: "erp.supplier.delayed",
        source: "mock-erp",
        subject_type: "supplier",
        subject_id: "SUP-A",
        payload: {
          supplier: "Supplier A",
          delay_days: 7,
          impacted_orders: ["SO-10291"],
          reason: "原料到货延期",
          product: "X100",
        },
        dispatch: true,
      });
      const dispatch = result.dispatches[0];
      setMessage(
        dispatch
          ? `事件已分发：${DISPATCH_ACTION_LABEL[dispatch.action] || dispatch.action}` +
              (dispatch.status ? `（${formatStatusLabel(dispatch.status)}）` : "")
          : "事件已发布",
      );
      await load();
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "发布失败");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">自动化</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-ink">自动化</h1>
          <p className="mt-1 text-sm text-muted">
            事件 → 订阅 → 工作流 → Agent 任务（演示：Supplier A 延期）。
          </p>
        </div>
        <button
          type="button"
          className="border border-line bg-ink px-4 py-2 text-sm text-white"
          disabled={busy}
          onClick={() => void publishSupplierDelay()}
        >
          模拟 ERP 延期事件
        </button>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {message ? <p className="text-sm text-muted">{message}</p> : null}

      <section className="space-y-3">
        <h2 className="text-lg font-semibold text-ink">工作流</h2>
        <div className="grid gap-4 md:grid-cols-2">
          {workflows.map((item) => (
            <div key={item.id} className="border border-line bg-panel p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="font-semibold text-ink">{item.name}</div>
                  <div className="mt-1 text-xs text-muted">
                    触发方式：{TRIGGER_LABEL[item.trigger_type] || item.trigger_type}
                  </div>
                </div>
                <StatusBadge status={item.status} />
              </div>
              <p className="mt-3 text-sm text-muted">{item.description}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-lg font-semibold text-ink">事件订阅</h2>
        <div className="grid gap-4 md:grid-cols-2">
          {subscriptions.map((item) => (
            <div key={item.id} className="border border-line bg-panel p-4">
              <div className="font-semibold text-ink">{item.name}</div>
              <div className="mt-2 space-y-1 text-xs text-muted">
                <div>事件：{EVENT_TYPE_LABEL[item.event_type] || item.event_type}</div>
                <div>
                  来源：{SOURCE_LABEL[item.source_filter || ""] || item.source_filter || "全部"}
                </div>
                <div>状态：{item.enabled ? "已启用" : "已停用"}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-lg font-semibold text-ink">最近事件</h2>
        <div className="space-y-3">
          {events.slice(0, 8).map((item) => (
            <div key={item.id} className="border border-line bg-panel p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="font-semibold text-ink">
                  {EVENT_TYPE_LABEL[item.type] || item.type}
                </div>
                <StatusBadge status={item.status} />
              </div>
              <div className="mt-1 text-xs text-muted">
                来源 {SOURCE_LABEL[item.source] || item.source}
                {item.subject_type
                  ? ` · ${SUBJECT_LABEL[item.subject_type] || item.subject_type} ${item.subject_id || ""}`
                  : ""}
              </div>
              <EventPayloadSummary payload={item.payload || {}} />
            </div>
          ))}
          {!events.length ? <p className="text-sm text-muted">暂无事件</p> : null}
        </div>
      </section>
    </div>
  );
}
