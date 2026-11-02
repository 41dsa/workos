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

const SYSTEM_PROTECTED_AGENT_CODES = new Set([
  "customer-service-agent",
  "knowledge-agent",
  "data-agent",
  "research-agent",
  "content-agent",
  "meeting-agent",
  "sales-agent",
  "scm-agent",
  "hr-agent",
  "gtm-agent",
  "ipd-agent",
  "operations-agent",
  "finance-agent",
]);

export function isSystemProtectedAgent(code?: string | null): boolean {
  return Boolean(code && SYSTEM_PROTECTED_AGENT_CODES.has(code));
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

const SOURCE_SYSTEM_LABEL: Record<string, string> = {
  "mock-crm": "模拟 CRM",
  "mock-erp": "模拟 ERP",
  "mock-oa": "模拟 OA",
};

export function formatSourceSystem(source?: string | null): string {
  if (!source) return "未知系统";
  return SOURCE_SYSTEM_LABEL[source] || source;
}

const BUSINESS_ENTITY_NAME_LABEL: Record<string, string> = {
  "ACME Corporation": "ACME 公司",
  "Global Retail Ltd": "环球零售",
  "Supplier A": "供应商 A",
  "Supplier B": "供应商 B",
  "Enterprise Suite": "企业套件",
  "ProMax 8": "ProMax 8",
};

export function formatBusinessEntityName(name?: string | null): string {
  if (!name) return "未命名";
  return BUSINESS_ENTITY_NAME_LABEL[name] || name;
}

const BUSINESS_VALUE_LABEL: Record<string, string> = {
  strategic: "战略级",
  enterprise: "企业级",
  growth: "成长级",
  NA: "北美",
  EU: "欧洲",
  "CN-East": "华东",
  "CN-South": "华南",
  "CN-North": "华北",
  "CN-West": "华西",
  open: "进行中",
  fulfilled: "已履约",
  delayed: "延期",
  cancelled: "已取消",
  closed: "已关闭",
  pending: "待处理",
  low: "低",
  medium: "中",
  high: "高",
  CNY: "人民币",
  USD: "美元",
  EUR: "欧元",
};

const FIELD_VALUE_MAP: Record<string, Record<string, string>> = {
  tier: {
    strategic: "战略级",
    enterprise: "企业级",
    growth: "成长级",
  },
  region: {
    NA: "北美",
    EU: "欧洲",
    "CN-East": "华东",
    "CN-South": "华南",
    "CN-North": "华北",
    "CN-West": "华西",
  },
  status: {
    open: "进行中",
    fulfilled: "已履约",
    delayed: "延期",
    cancelled: "已取消",
    closed: "已关闭",
    pending: "待处理",
  },
  risk: {
    low: "低",
    medium: "中",
    high: "高",
  },
  currency: {
    CNY: "人民币",
    USD: "美元",
    EUR: "欧元",
  },
};

export function formatBusinessFieldValue(fieldKey: string, value: unknown): string {
  if (value == null) return "—";
  if (typeof value === "boolean") return value ? "是" : "否";
  if (typeof value === "number") {
    if (fieldKey === "unit_price" || fieldKey === "list_price" || fieldKey === "price" || fieldKey === "amount") {
      return new Intl.NumberFormat("zh-CN", {
        style: "currency",
        currency: "CNY",
        maximumFractionDigits: 0,
      }).format(value);
    }
    return String(value);
  }
  if (typeof value === "string") {
    const byField = FIELD_VALUE_MAP[fieldKey]?.[value];
    if (byField) return byField;
    if (BUSINESS_VALUE_LABEL[value]) return BUSINESS_VALUE_LABEL[value];
    if (BUSINESS_ENTITY_NAME_LABEL[value]) return BUSINESS_ENTITY_NAME_LABEL[value];
    return value || "—";
  }
  if (Array.isArray(value)) {
    return value.map((item) => formatBusinessFieldValue(fieldKey, item)).join("、");
  }
  if (typeof value === "object") {
    return Object.entries(value as Record<string, unknown>)
      .map(([key, item]) => `${key} ${formatBusinessFieldValue(key, item)}`)
      .join(" · ");
  }
  return String(value);
}
