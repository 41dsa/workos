import { toolDisplayTitle } from "@/lib/execution/summarize-output";

type Dict = Record<string, unknown>;

const ACTION_LABEL: Record<string, string> = {
  "CRM.sendMessage": "向客户发送消息",
  "CRM.createOpportunity": "创建 CRM 商机",
  "OA.notify": "发送 OA 通知",
};

function asDict(value: unknown): Dict | null {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Dict) : null;
}

export function formatApprovalActionTitle(actionType: string, proposed?: Dict | null): string {
  if (ACTION_LABEL[actionType]) return ACTION_LABEL[actionType];
  const title = proposed?.title ? String(proposed.title) : "";
  const tool = proposed?.tool_code ? String(proposed.tool_code) : actionType;
  if (title) return title;
  return toolDisplayTitle(tool, actionType);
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
  if (tool) lines.push(`工具：${toolDisplayTitle(tool)}（${tool}）`);
  if (type) {
    const typeLabel = type === "tool" ? "工具调用" : type === "skill" ? "技能" : type;
    lines.push(`类型：${typeLabel}`);
  }
  if (data.risk_level) lines.push(`风险：${String(data.risk_level)}`);
  if (!lines.length) lines.push("暂无拟议动作明细");
  return lines;
}
