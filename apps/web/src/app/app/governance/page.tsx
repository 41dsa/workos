"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { RiskRulesPanel } from "@/components/policy/risk-rules-panel";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { AuditLog } from "@/lib/api/types-domain";

export default function GovernancePage() {
  const { user, loading, refresh } = useAuthSession();
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    apiClient
      .get<AuditLog[]>("/audit-logs?limit=50")
      .then((data) => {
        if (!cancelled) {
          setLogs(data);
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

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">AI 治理</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">AI 治理</h1>
        <p className="mt-1 text-sm text-muted">风险策略、审批门禁与审计日志；Audit 只增不删。</p>
      </div>
      <RiskRulesPanel />
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      <div className="space-y-3">
        {logs.map((log) => (
          <div key={log.id} className="border border-line bg-panel p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="font-semibold text-ink">{log.action}</div>
              <div className="text-xs text-muted">
                {log.created_at ? new Date(log.created_at).toLocaleString() : ""}
              </div>
            </div>
            <div className="mt-1 text-xs text-muted">
              {log.actor_type}
              {log.actor_id ? `/${log.actor_id.slice(0, 8)}` : ""} · {log.resource_type}/
              {log.resource_id?.slice(0, 8) || "-"}
            </div>
            <pre className="mt-3 overflow-auto text-xs text-muted">
              {JSON.stringify(
                {
                  before: log.before_data,
                  after: log.after_data,
                  metadata: log.metadata,
                },
                null,
                2,
              )}
            </pre>
          </div>
        ))}
      </div>
    </div>
  );
}
