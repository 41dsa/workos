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

### Runtime ≠ Workflow

```text
Agent → Runtime Gateway → Runtime → RuntimeResource → Dify/Coze/n8n/LangGraph
```

- **Runtime**：连接 / Credential / Capability / Health / Config / Test / Observability。
- **RuntimeResource**：登记 Workflow / Bot / Graph（id、type、input_schema…），不是厂商工作流编辑器。
- Provider 专有字段放 `runtimes.config`（JSONB），不硬编码进主表列。
- 试跑 = **Runtime Test**；结果为统一 `RuntimeResult`：`execution_id`（WorkOS）+ `provider_ref`（如 Dify `workflow_run_id`），禁止把 Dify task_id 当 WorkOS task_id。

### Dify

- Endpoint：Base URL（如 `http://localhost` / `http://host.docker.internal`）。
- API Key：Workflow 应用密钥。
- 执行：`POST {base}/v1/workflows/run`，`{ inputs, response_mode: "blocking", user }`。
- Agent reasoning 仍可走 Runtime；Skill / Tool 走 Tool Mesh。
