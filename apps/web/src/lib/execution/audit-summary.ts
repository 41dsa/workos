import { formatApprovalActionTitle } from "@/lib/execution/approval-summary";
import { formatStatusLabel } from "@/components/common/status-badge";

type Dict = Record<string, unknown>;

const ACTION_LABEL: Record<string, string> = {
  "auth.login": "用户登录",
  "approval.created": "创建审批单",
  "approval.approved": "批准审批",
  "approval.rejected": "拒绝审批",
  "approval.modified": "修改审批",
  "approval.delegated": "转交审批",
  "integration.sync": "同步企业集成",
  "integration.test": "测试企业连接",
  "agent.published": "发布 Agent",
  "agent.updated": "更新 Agent",
  "agent.paused": "暂停 Agent",
  "task.completed": "任务完成",
  "task.failed": "任务失败",
};

const ACTOR_LABEL: Record<string, string> = {
  user: "用户",
  system: "系统",
  agent: "Agent",
};

const RESOURCE_LABEL: Record<string, string> = {
  approval: "审批",
  task: "任务",
  integration: "集成",
  agent: "Agent",
  user: "用户",
  policy: "策略",
};

function asDict(value: unknown): Dict | null {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Dict) : null;
}

export function formatAuditAction(action: string): string {
  return ACTION_LABEL[action] || action;
}

export function summarizeAuditLog(log: {
  action: string;
  actor_type: string;
  actor_id?: string | null;
  resource_type?: string | null;
  resource_id?: string | null;
  before_data?: Record<string, unknown> | null;
  after_data?: Record<string, unknown> | null;
  metadata?: Record<string, unknown> | null;
}): { title: string; lines: string[] } {
  const after = asDict(log.after_data) || {};
  const before = asDict(log.before_data) || {};
  const meta = asDict(log.metadata) || {};
  const lines: string[] = [];

  const actor = ACTOR_LABEL[log.actor_type] || log.actor_type;
  const resource = RESOURCE_LABEL[log.resource_type || ""] || log.resource_type || "资源";
  lines.push(
    `操作者：${actor}${log.actor_id ? `（${String(log.actor_id).slice(0, 8)}…）` : ""}`,
  );
  lines.push(
    `对象：${resource}${log.resource_id ? `（${String(log.resource_id).slice(0, 8)}…）` : ""}`,
  );

  if (log.action.startsWith("approval.")) {
    const actionType = String(after.action_type || before.action_type || "");
    const risk = String(after.risk_level || before.risk_level || "");
    const taskId = String(after.task_id || before.task_id || "");
    if (actionType) {
      lines.push(`动作：${formatApprovalActionTitle(actionType, after.proposed_action as Dict)}`);
    }
    if (risk) lines.push(`风险：${formatStatusLabel(risk)}`);
    if (taskId) lines.push(`任务：${taskId.slice(0, 8)}…`);
    if (after.comment) lines.push(`意见：${String(after.comment)}`);
  }

  if (log.action.startsWith("integration.")) {
    if (after.provider) lines.push(`系统：${String(after.provider)}`);
    if (after.upserted != null) lines.push(`同步对象：${String(after.upserted)} 条`);
  }

  if (log.action === "auth.login" && (after.username || meta.username)) {
    lines.push(`账号：${String(after.username || meta.username)}`);
  }

  return {
    title: formatAuditAction(log.action),
    lines,
  };
}
