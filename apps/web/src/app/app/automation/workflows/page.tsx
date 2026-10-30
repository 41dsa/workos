"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { EnterpriseEvent, EventSubscription, Workflow } from "@/lib/api/types-domain";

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
        },
        dispatch: true,
      });
      const dispatch = result.dispatches[0];
      setMessage(
        dispatch
          ? `事件已分发：${dispatch.action} ${dispatch.workflow_run_id ?? ""} (${dispatch.status ?? ""})`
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
            Event → Subscription → Workflow → Agent Task（Demo：Supplier A 延期）。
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
                    {item.code} · {item.trigger_type}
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
              <div className="mt-2 text-xs text-muted">
                {item.event_type} · source={item.source_filter || "*"} ·{" "}
                {item.enabled ? "enabled" : "disabled"}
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
                <div className="font-semibold text-ink">{item.type}</div>
                <StatusBadge status={item.status} />
              </div>
              <div className="mt-1 text-xs text-muted">
                {item.source} · {item.subject_type}/{item.subject_id}
              </div>
              <pre className="mt-3 overflow-auto text-xs text-muted">
                {JSON.stringify(item.payload, null, 2)}
              </pre>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
