"use client";

import { useState } from "react";

import {
  formatApprovalActionTitle,
  formatApprovalImpact,
  formatProposedActionLines,
} from "@/lib/execution/approval-summary";

type Props = {
  actionType: string;
  proposedAction?: Record<string, unknown> | null;
  impact?: Record<string, unknown> | null;
  /** 策略引擎原始判定文案，仅放入调试区，不作为主文案 */
  policyReason?: string | null;
  compact?: boolean;
};

export function ApprovalActionSummary({
  actionType,
  proposedAction,
  impact,
  policyReason,
  compact = false,
}: Props) {
  const [openRaw, setOpenRaw] = useState(false);
  const title = formatApprovalActionTitle(actionType, proposedAction);
  const impactLines = formatApprovalImpact(impact);
  const actionLines = formatProposedActionLines(proposedAction);

  return (
    <div className="space-y-3">
      <div className="rounded border border-line bg-surface/60 px-3 py-2 text-sm">
        <div className="font-medium text-ink">{title}</div>
        {!compact ? (
          <ul className="mt-2 space-y-1 text-xs text-muted">
            {actionLines.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        ) : null}
      </div>

      <div className="rounded border border-line bg-surface/60 px-3 py-2 text-sm">
        <div className="text-xs text-muted">业务影响</div>
        <ul className="mt-1 space-y-1 text-ink">
          {impactLines.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      </div>

      <div>
        <button type="button" className="text-xs text-primary" onClick={() => setOpenRaw((v) => !v)}>
          {openRaw ? "收起原始数据" : "查看原始数据（调试）"}
        </button>
        {openRaw ? (
          <pre className="mt-2 max-h-56 overflow-auto rounded border border-line bg-white p-2 text-xs text-muted">
            {JSON.stringify(
              {
                proposed_action: proposedAction,
                impact,
                policy_reason: policyReason || null,
              },
              null,
              2,
            )}
          </pre>
        ) : null}
      </div>
    </div>
  );
}
