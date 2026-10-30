"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { RiskRulesPanel } from "@/components/policy/risk-rules-panel";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { AuditLog } from "@/lib/api/types-domain";
import { summarizeAuditLog } from "@/lib/execution/audit-summary";

function AuditLogCard({ log }: { log: AuditLog }) {
  const [openRaw, setOpenRaw] = useState(false);
  const summary = summarizeAuditLog(log);
  const risk = String(log.after_data?.risk_level || log.before_data?.risk_level || "");

  return (
    <div className="border border-line bg-panel p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <div className="font-semibold text-ink">{summary.title}</div>
          {risk ? <StatusBadge status={risk} /> : null}
        </div>
        <div className="text-xs text-muted">
          {log.created_at ? new Date(log.created_at).toLocaleString() : ""}
        </div>
      </div>
      <ul className="mt-2 space-y-1 text-sm text-muted">
        {summary.lines.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
      <button
        type="button"
        className="mt-3 text-xs text-primary"
        onClick={() => setOpenRaw((value) => !value)}
      >
        {openRaw ? "收起原始数据" : "查看原始数据（调试）"}
      </button>
      {openRaw ? (
        <pre className="mt-2 max-h-56 overflow-auto rounded border border-line bg-white p-2 text-xs text-muted">
          {JSON.stringify(
            {
              action: log.action,
              before: log.before_data,
              after: log.after_data,
              metadata: log.metadata,
            },
            null,
            2,
          )}
        </pre>
      ) : null}
    </div>
  );
}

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
      <section className="space-y-3">
        <h2 className="font-medium text-ink">审计日志</h2>
        {logs.map((log) => (
          <AuditLogCard key={log.id} log={log} />
        ))}
        {!logs.length ? <p className="text-sm text-muted">暂无审计记录</p> : null}
      </section>
    </div>
  );
}
