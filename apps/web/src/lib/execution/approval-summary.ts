import { toolDisplayTitle } from "@/lib/execution/summarize-output";

type Dict = Record<string, unknown>;

const ACTION_LABEL: Record<string, string> = {
  "CRM.sendMessage": "向客户发送消息",
  "CRM.createOpportunity": "创建 CRM 商机",
  "OA.notify": "发送 OA 通知",
};

export function formatApprovalActionTitle(actionType: string, proposed?: Dict | null): string {
  if (ACTION_LABEL[actionType]) return ACTION_LABEL[actionType];
  const title = proposed?.title ? String(proposed.title) : "";
  const tool = proposed?.tool_code ? String(proposed.tool_code) : actionType;
  if (title) return title;
  return toolDisplayTitle(tool, actionType);
}

/** 业务可读的「为何进入审批」说明；不含 tool code / 策略内部字段。 */
export function formatApprovalGateSummary(riskLevel: string): string {
  switch (riskLevel) {
    case "R5":
      return "高风险操作，必须人工批准后才会执行";
    case "R4":
      return "对外发送，需人工批准后才会执行";
    case "R3":
      return "涉及业务数据变更，需确认后执行";
    default:
      return "按策略需人工确认后继续执行";
  }
}

export function formatApprovalBusinessWhy(params: {
  actionType: string;
  proposedAction?: Dict | null;
  taskTitle?: string | null;
}): string {
  const action = formatApprovalActionTitle(params.actionType, params.proposedAction);
  const task = params.taskTitle?.trim();
  if (task) {
    return `任务「${task}」执行到「${action}」，需要你确认后才能继续。`;
  }
  return `准备执行「${action}」，需要你确认后才能继续。`;
}

export function formatApprovalImpact(impact?: Dict | null): string[] {
  const data = impact || {};
  const lines: string[] = [];
  if (data.customer) lines.push(`客户：${String(data.customer)}`);
  if (data.product) lines.push(`产品：${String(data.product)}`);
  if (data.quantity != null) lines.push(`数量：${String(data.quantity)}`);
  if (data.supplier) lines.push(`供应商：${String(data.supplier)}`);
  if (data.amount != null) lines.push(`金额：${String(data.amount)}`);
  if (!lines.length && data.task_id) lines.push("将继续当前任务后续步骤");
  if (!lines.length) lines.push("暂无结构化影响说明");
  return lines;
}

export function formatProposedActionLines(proposed?: Dict | null): string[] {
  const data = proposed || {};
  const lines: string[] = [];
  const title = data.title ? String(data.title) : "";
  const tool = data.tool_code ? String(data.tool_code) : "";
  const type = data.type ? String(data.type) : "";
  if (title) lines.push(`动作：${title}`);
  if (tool) lines.push(`工具：${toolDisplayTitle(tool)}`);
  if (type) {
    const typeLabel = type === "tool" ? "工具调用" : type === "skill" ? "技能" : type;
    lines.push(`类型：${typeLabel}`);
  }
  if (data.risk_level) {
    const risk = String(data.risk_level);
    const riskLabel: Record<string, string> = {
      R0: "R0 公开",
      R1: "R1 内部查询",
      R2: "R2 内容生成",
      R3: "R3 业务修改",
      R4: "R4 对外发送",
      R5: "R5 高风险",
    };
    lines.push(`风险：${riskLabel[risk] || risk}`);
  }
  if (!lines.length) lines.push("暂无拟议动作明细");
  return lines;
}
