# Agent

## 种子 Agents

Sales / Customer Service / SCM / HR / GTM / IPD / Knowledge / Operations / Finance。

## 执行模型

1. 创建 Task（可选指定 `agent_id`）
2. Planner 生成 `ExecutionPlan`
3. TaskEngine 逐步执行：`reasoning` / `retrieval` / `skill` / `tool`
4. Tool 经 Tool Mesh → Mock ERP/CRM/OA（或 Runtime Gateway）
5. Policy 评估风险；R4/R5 创建 Approval 并进入 `WAITING_APPROVAL`
6. 批准后 `continue_after_approval` 恢复执行
7. Observability 重建 Trace；关键动作写 Audit

## 计划模板

### Sales（询盘）

`CRM.getCustomer` → `ERP.getProduct` → `ERP.getInventory` → `ERP.getPrice` → 报价 Skill → `CRM.createOpportunity` → `CRM.sendMessage`(R4)

### SCM（供应链）

`ERP.getOrders` → `ERP.getInventory` → 风险研判 Skill → `OA.notify`

### Knowledge

理解问题 → Hybrid Retrieval → 带来源回答 Skill

## Skill vs Tool

- **Skill**：业务能力（如「判断询盘是否可报价」），可编排多个 Tool。
- **Tool**：系统能力边界（`CRM.*` / `ERP.*` / `OA.*`），必须带 schema、risk、审计。

## Runtime

Agent 绑定 `runtime_id`。reasoning 步骤可走 RuntimeGateway（默认 Mock）。外部 Runtime 通过 Adapter 接入，业务层不直连厂商 SDK。

### Dify Workflow

- 页面 Endpoint 填 **Base URL**（如 `http://localhost`）；也可粘贴完整 `http://localhost/v1/workflows/run`，Adapter 会自动截成 Base。
- API Key：Dify 应用的 Workflow API Key（`Authorization: Bearer …`）。
- 执行：`POST {base}/v1/workflows/run`，body 为 `{ inputs, response_mode: "blocking", user }`（与官方 curl 一致；同步执行使用 blocking）。
- 仅 reasoning 步骤走 Dify；Skill / Tool 仍走本系统 Tool Mesh。
