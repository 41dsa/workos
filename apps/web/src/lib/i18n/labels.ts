/** Display labels for seeded Agent codes (DB may still store English names). */
const AGENT_NAME_BY_CODE: Record<string, string> = {
  "sales-agent": "销售 Agent",
  "customer-service-agent": "客服 Agent",
  "scm-agent": "供应链 Agent",
  "hr-agent": "人事 Agent",
  "gtm-agent": "市场增长 Agent",
  "ipd-agent": "产品研发 Agent",
  "knowledge-agent": "知识 Agent",
  "operations-agent": "运营 Agent",
  "finance-agent": "财务 Agent",
  "data-agent": "数据分析 Agent",
  "research-agent": "研究 Agent",
  "content-agent": "内容运营 Agent",
  "meeting-agent": "会议文档 Agent",
};

const AGENT_NAME_BY_ENGLISH: Record<string, string> = {
  "Sales Agent": "销售 Agent",
  "Customer Service Agent": "客服 Agent",
  "SCM Agent": "供应链 Agent",
  "HR Agent": "人事 Agent",
  "GTM Agent": "市场增长 Agent",
  "IPD Agent": "产品研发 Agent",
  "Knowledge Agent": "知识 Agent",
  "Operations Agent": "运营 Agent",
  "Finance Agent": "财务 Agent",
  "Data Agent": "数据分析 Agent",
  "Research Agent": "研究 Agent",
  "Content Agent": "内容运营 Agent",
  "Meeting Agent": "会议文档 Agent",
};

export function formatAgentName(agent: { code?: string | null; name?: string | null }): string {
  if (agent.code && AGENT_NAME_BY_CODE[agent.code]) {
    return AGENT_NAME_BY_CODE[agent.code];
  }
  if (agent.name && AGENT_NAME_BY_ENGLISH[agent.name]) {
    return AGENT_NAME_BY_ENGLISH[agent.name];
  }
  return agent.name || agent.code || "未命名 Agent";
}

const BUSINESS_OBJECT_TYPE_LABEL: Record<string, string> = {
  employee: "员工",
  customer: "客户",
  product: "产品",
  order: "订单",
  supplier: "供应商",
  project: "项目",
  contract: "合同",
  ticket: "工单",
  opportunity: "商机",
  campaign: "营销活动",
  invoice: "发票",
  shipment: "发货单",
};

export function formatBusinessObjectType(objectType?: string | null): string {
  if (!objectType) return "业务对象";
  return BUSINESS_OBJECT_TYPE_LABEL[objectType] || objectType;
}
