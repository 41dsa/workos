type Dict = Record<string, unknown>;

const TOOL_TITLE: Record<string, string> = {
  "CRM.getCustomer": "查询客户",
  "CRM.createOpportunity": "创建商机",
  "CRM.sendMessage": "发送客户",
  "ERP.getProduct": "查询产品",
  "ERP.getInventory": "查询库存",
  "ERP.getPrice": "查询价格",
  "ERP.getOrders": "查询订单",
  "OA.notify": "通知采购",
  query_order_statistics: "统计订单",
  query_sales_summary: "汇总销售",
  query_ticket_statistics: "统计工单",
  query_logistics_statistics: "统计物流",
  query_customer_statistics: "统计客户",
  web_search: "网页检索",
  query_customer: "查询客户",
  query_order: "查询订单",
  query_logistics: "查询物流",
  create_ticket: "创建工单",
  reply_customer: "回复客户",
  draft_content: "生成内容草稿",
  publish_content: "发布内容",
  summarize_meeting: "生成会议纪要",
  extract_action_items: "提取行动项",
};

const TIER_LABEL: Record<string, string> = {
  strategic: "战略客户",
  enterprise: "企业客户",
  growth: "成长客户",
};

function asDict(value: unknown): Dict | null {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Dict) : null;
}

function money(value: unknown, currency = "CNY"): string | null {
  const num = typeof value === "number" ? value : Number(value);
  if (!Number.isFinite(num)) return null;
  try {
    return new Intl.NumberFormat("zh-CN", {
      style: "currency",
      currency,
      maximumFractionDigits: 0,
    }).format(num);
  } catch {
    return `${currency} ${num}`;
  }
}

export function toolDisplayTitle(toolCode?: string | null, fallback?: string | null): string {
  if (toolCode && TOOL_TITLE[toolCode]) return TOOL_TITLE[toolCode];
  return fallback || toolCode || "步骤";
}

export function summarizeExecutionOutput(input: {
  kind?: string;
  type?: string;
  tool_code?: string | null;
  title?: string | null;
  output?: unknown;
}): { summary: string; lines: string[] } | null {
  const output = asDict(input.output);
  if (!output) return null;

  const tool = String(input.tool_code || output.tool || "");
  const lines: string[] = [];

  if (tool === "CRM.getCustomer" || output.customer_id) {
    const tier = String(output.tier || "");
    lines.push(
      `客户 ${String(output.name || output.customer_id || "未知")}` +
        (tier ? `（${TIER_LABEL[tier] || tier}）` : ""),
    );
    if (output.owner) lines.push(`负责人 ${String(output.owner)}`);
    if (output.region) lines.push(`区域 ${String(output.region)}`);
    return { summary: lines[0], lines };
  }

  if (tool === "ERP.getProduct" || (output.sku && output.list_price != null && !output.available_qty)) {
    const price = money(output.list_price, String(output.currency || "CNY"));
    lines.push(`产品 ${String(output.name || output.sku)}`);
    if (output.unit) lines.push(`单位 ${String(output.unit)}`);
    if (price) lines.push(`标价 ${price}`);
    return { summary: lines.join(" · "), lines };
  }

  if (tool === "ERP.getInventory" || output.available_qty != null) {
    lines.push(
      `库存可用 ${String(output.available_qty)}${output.sku ? `（${String(output.sku)}）` : ""}`,
    );
    if (output.warehouse) lines.push(`仓库 ${String(output.warehouse)}`);
    if (output.reserved_qty != null) lines.push(`已预留 ${String(output.reserved_qty)}`);
    return { summary: lines.join(" · "), lines };
  }

  if (tool === "ERP.getPrice" || output.unit_price != null) {
    const price = money(output.unit_price, String(output.currency || "CNY"));
    lines.push(`成交参考价 ${price || String(output.unit_price)}`);
    if (output.moq != null) lines.push(`起订量 ${String(output.moq)}`);
    if (output.sku) lines.push(`SKU ${String(output.sku)}`);
    return { summary: lines.join(" · "), lines };
  }

  if (tool === "CRM.createOpportunity" || output.opportunity_id) {
    const amount = money(output.amount, String(output.currency || "CNY"));
    lines.push(`已创建商机 ${String(output.opportunity_id || output.name || "")}`.trim());
    if (amount) lines.push(`金额 ${amount}`);
    if (output.stage) lines.push(`阶段 ${String(output.stage)}`);
    return { summary: lines.join(" · "), lines };
  }

  if (tool === "CRM.sendMessage" || output.message_id) {
    lines.push(
      `已通过 ${String(output.channel || "邮件")} ${
        output.status === "sent" || output.status === "queued_for_approval" ? "处理" : "发送"
      }客户消息`,
    );
    if (output.to_customer) lines.push(`收件方 ${String(output.to_customer)}`);
    if (output.subject) lines.push(`主题 ${String(output.subject)}`);
    return { summary: lines[0], lines };
  }

  if (tool === "ERP.getOrders" || Array.isArray(output.orders)) {
    const orders = Array.isArray(output.orders) ? output.orders : [];
    const count = Number(output.count ?? orders.length);
    lines.push(`供应商 ${String(output.supplier || "未知")} 关联订单 ${count} 笔`);
    for (const item of orders.slice(0, 3)) {
      const row = asDict(item);
      if (!row) continue;
      lines.push(
        `${String(row.order_no || "订单")} · ${String(row.product_source_id || "")} × ${String(
          row.quantity ?? "",
        )} · ${String(row.status || "")}`,
      );
    }
    return { summary: lines[0], lines };
  }

  if (tool === "OA.notify" || output.notification_id) {
    lines.push(`已通知 ${String(output.to_department || "相关方")}`);
    if (output.title) lines.push(String(output.title));
    if (output.message) lines.push(String(output.message));
    return { summary: lines[0], lines };
  }

  if (typeof output.answer === "string") {
    lines.push(output.answer);
    const sources = Array.isArray(output.sources) ? output.sources : [];
    for (const source of sources.slice(0, 3)) {
      const row = asDict(source);
      if (!row) continue;
      lines.push(`来源：${String(row.document_name || "文档")}`);
    }
    return { summary: output.answer.slice(0, 120), lines };
  }

  if (Array.isArray(output.hits)) {
    const hits = output.hits as unknown[];
    lines.push(`检索命中 ${hits.length} 条知识`);
    for (const hit of hits.slice(0, 3)) {
      const row = asDict(hit);
      if (!row) continue;
      lines.push(
        `${String(row.document_name || row.space_name || "文档")}（相关度 ${String(row.score ?? "")}）`,
      );
    }
    return { summary: lines[0], lines };
  }

  if (typeof output.recommendation === "string") {
    lines.push(String(output.recommendation));
    const quote = asDict(output.quote);
    if (quote) {
      const amount = money(quote.amount, String(quote.currency || "CNY"));
      if (amount) lines.push(`建议报价 ${amount}`);
      if (quote.available_qty != null) lines.push(`可用库存 ${String(quote.available_qty)}`);
    }
    if (output.risk) lines.push(`风险等级 ${String(output.risk)}`);
    return { summary: String(output.recommendation), lines };
  }

  if (typeof output.reasoning === "string" || typeof output.skill === "string") {
    const text = String(output.reasoning || output.skill || output.status || "已完成");
    return { summary: text, lines: [text] };
  }

  return null;
}
