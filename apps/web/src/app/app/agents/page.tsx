"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { Agent } from "@/lib/api/types-domain";

export default function AgentsPage() {
  const { user, loading, refresh } = useAuthSession();
  const [agents, setAgents] = useState<Agent[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    apiClient
      .get<Agent[]>("/agents")
      .then((data) => {
        if (!cancelled) {
          setAgents(data);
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
        <h1 className="text-2xl font-semibold">AI 员工</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">AI 员工</h1>
        <p className="mt-1 text-sm text-muted">已接入 Stage 3 Agent / Skill / Tool 数据。</p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {agents.map((agent) => (
          <div key={agent.id} className="border border-line bg-panel p-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="font-semibold text-ink">{agent.name}</div>
                <div className="mt-1 text-xs text-muted">{agent.code}</div>
              </div>
              <StatusBadge status={agent.status} />
            </div>
            <p className="mt-3 text-sm text-muted">{agent.goal}</p>
            <div className="mt-4 flex flex-wrap gap-3 text-xs text-muted">
              <span>风险 {agent.risk_level}</span>
              <span>Skills {agent.skill_ids.length}</span>
              <span>Tools {agent.tool_ids.length}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
