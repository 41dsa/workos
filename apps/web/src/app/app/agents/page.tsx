"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { Agent, Task } from "@/lib/api/types-domain";
import { formatAgentName } from "@/lib/i18n/labels";

export default function AgentsPage() {
  const { user, loading, refresh } = useAuthSession();
  const [agents, setAgents] = useState<Agent[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    Promise.all([apiClient.get<Agent[]>("/agents"), apiClient.get<Task[]>("/tasks")])
      .then(([agentData, taskData]) => {
        if (cancelled) return;
        setAgents(agentData);
        setTasks(taskData);
        setError(null);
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
        <p className="mt-1 text-sm text-muted">
          统一管理客服、内容、会议、企业知识、数据分析、竞品研究等数字员工；详情页查看 Skill / Tool /
          任务与 Trace。
        </p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {agents.map((agent) => {
          const related = tasks.filter((task) => task.agent_id === agent.id);
          const success = related.filter((task) => task.status === "COMPLETED").length;
          const rate = related.length ? Math.round((success / related.length) * 100) : 0;
          return (
            <Link
              key={agent.id}
              href={`/app/agents/${agent.id}`}
              className="border border-line bg-panel p-4 hover:border-ink"
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="font-semibold text-ink">{formatAgentName(agent)}</div>
                  <div className="mt-1 text-xs text-muted">
                    {agent.code} · {agent.role || "数字员工"}
                  </div>
                  {agent.code === "data-agent" ? (
                    <div className="mt-2 text-xs text-primary">运营统计 · 订单/销售/工单/物流</div>
                  ) : null}
                  {agent.code === "knowledge-agent" ? (
                    <div className="mt-2 text-xs text-primary">
                      企业知识 · Dify RAG / 失败时本地检索 + DeepSeek 整理
                    </div>
                  ) : null}
                  {agent.code === "research-agent" ? (
                    <div className="mt-2 text-xs text-primary">竞品研究 · web_search</div>
                  ) : null}
                  {agent.code === "customer-service-agent" ? (
                    <div className="mt-2 text-xs text-primary">客诉处理 · 回复需 R4 审批</div>
                  ) : null}
                  {agent.code === "content-agent" ? (
                    <div className="mt-2 text-xs text-primary">内容成稿 · 发布需 R4 审批</div>
                  ) : null}
                  {agent.code === "meeting-agent" ? (
                    <div className="mt-2 text-xs text-primary">会议纪要 · 行动项提取</div>
                  ) : null}
                </div>
                <StatusBadge status={agent.status} />
              </div>
              <p className="mt-3 line-clamp-3 text-sm text-muted">{agent.goal}</p>
              <div className="mt-4 flex flex-wrap gap-3 text-xs text-muted">
                <span>风险 {agent.risk_level}</span>
                <span>Skills {agent.skill_ids.length}</span>
                <span>Tools {agent.tool_ids.length}</span>
                <span>Tasks {related.length}</span>
                <span>成功率 {rate}%</span>
              </div>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
