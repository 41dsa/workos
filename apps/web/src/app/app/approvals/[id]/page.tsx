"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { ApprovalActionSummary } from "@/components/approval/action-summary";
import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge, formatStatusLabel } from "@/components/common/status-badge";
import { RiskRulesPanel } from "@/components/policy/risk-rules-panel";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import {
  formatApprovalActionTitle,
  formatApprovalBusinessWhy,
  formatApprovalGateSummary,
} from "@/lib/execution/approval-summary";

type Approval = {
  id: string;
  task_id: string;
  task_title?: string | null;
  action_type: string;
  risk_level: string;
  reason: string;
  status: string;
  proposed_action: Record<string, unknown>;
  impact?: Record<string, unknown> | null;
  comment?: string | null;
};

export default function ApprovalDetailPage() {
  const params = useParams<{ id: string }>();
  const { user, loading, refresh } = useAuthSession();
  const [item, setItem] = useState<Approval | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const data = await apiClient.get<Approval>(`/approvals/${params.id}`);
    setItem(data);
  }, [params.id]);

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

  async function decide(action: "approve" | "reject") {
    setBusy(true);
    try {
      await apiClient.post(`/approvals/${params.id}/${action}`, {
        comment: action === "approve" ? "同意执行" : "拒绝执行",
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "操作失败");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) return <LoginPanel onSuccess={() => void refresh()} />;
  if (!item && !error) return <p className="text-sm text-muted">加载审批…</p>;

  return (
    <div className="space-y-6">
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {item ? (
        <>
          <div>
            <Link href="/app/approvals" className="text-sm text-primary">
              ← 审批中心
            </Link>
            <div className="mt-2 flex flex-wrap items-start justify-between gap-3">
              <div>
                <h1 className="text-2xl font-semibold text-ink">
                  {formatApprovalActionTitle(item.action_type, item.proposed_action)}
                </h1>
                <p className="mt-1 text-sm text-muted">
                  {formatApprovalGateSummary(item.risk_level)}
                </p>
              </div>
              <div className="flex gap-2">
                <StatusBadge status={item.risk_level} />
                <StatusBadge status={item.status} />
              </div>
            </div>
          </div>

          <RiskRulesPanel highlight={item.risk_level} />

          <div className="grid gap-4 md:grid-cols-2">
            <section className="border border-line bg-panel p-4">
              <h2 className="font-medium">为什么要做</h2>
              <p className="mt-2 text-sm text-muted">
                {formatApprovalBusinessWhy({
                  actionType: item.action_type,
                  proposedAction: item.proposed_action,
                  taskTitle: item.task_title,
                })}
              </p>
            </section>
            <section className="border border-line bg-panel p-4">
              <h2 className="font-medium">风险与后果</h2>
              <p className="mt-2 text-sm text-muted">
                当前动作风险为 {formatStatusLabel(item.risk_level)}。
                批准后将继续执行外部动作；拒绝则任务终止于当前步骤。
              </p>
            </section>
            <section className="border border-line bg-panel p-4 md:col-span-2">
              <h2 className="mb-3 font-medium">准备做什么 / 影响什么</h2>
              <ApprovalActionSummary
                actionType={item.action_type}
                proposedAction={item.proposed_action}
                impact={item.impact}
                policyReason={item.reason}
              />
            </section>
          </div>

          <div className="text-sm text-muted">
            任务：
            <Link href={`/app/tasks/${item.task_id}`} className="text-primary">
              {item.task_title?.trim() || item.task_id.slice(0, 8) + "…"}
            </Link>
          </div>

          {item.status === "pending" ? (
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={busy}
                onClick={() => void decide("approve")}
                className="bg-primary px-4 py-2 text-sm text-white disabled:opacity-60"
              >
                批准
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => void decide("reject")}
                className="border border-line px-4 py-2 text-sm disabled:opacity-60"
              >
                拒绝
              </button>
              <Link href={`/app/tasks/${item.task_id}`} className="border border-line px-4 py-2 text-sm">
                人工接管
              </Link>
            </div>
          ) : (
            <p className="text-sm text-muted">
              已决策：{item.comment || formatStatusLabel(item.status)}
            </p>
          )}
        </>
      ) : null}
    </div>
  );
}
