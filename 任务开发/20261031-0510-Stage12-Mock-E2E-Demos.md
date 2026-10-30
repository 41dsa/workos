# 任务记录：Stage 12 Mock ERP/CRM/OA 端到端业务演示

- 日期：2026-10-31
- 阶段：Stage 12
- 状态：已完成

## 本次完成内容

### Adapters / Tool Mesh

- `adapters/erp|crm|oa/mock.py`：新增 `execute(tool_code, …)`，支持读写企业系统能力
- `adapters/enterprise/tool_mesh.py`：按 Tool 路由到 ERP / CRM / OA
- `adapters/enterprise/mock_tools.py`：BO 读增强 + Adapter 写回（商机 upsert）

### Planner / TaskEngine / Workflow

- SCM 计划：`ERP.getOrders` → `ERP.getInventory` → 风险研判 → `OA.notify`
- Knowledge / 报价 / 供应链 Skill 输出带结构化结果与来源
- Workflow `notify` 步骤调用 `OA.notify`
- 修复：有明确 `agent_code` 时不再被询盘启发式误判

### Demo 编排

- `services/demo_service`：三条 Demo（inquiry / supplier-risk / knowledge-qa）
- API：`GET /demos`、`GET /demos/{code}`、`POST /demos/{code}/run`
- Seed：新增 `ERP.getOrders`、`OA.notify`，SCM Agent 绑定补齐

### 前端

- `/app/demos` 业务演示页（一键跑完 / 跑到待审批）
- 侧栏与工作台入口

## 验收

| 项 | 结果 |
| --- | --- |
| `test_enterprise_adapters` | 通过 |
| `test_planner`（含 SCM/Knowledge） | 通过 |
| `test_demo_api` 三条 Demo | 通过 |
| 询盘 / 审批回归 | 通过 |
| `apps/web` build（含 `/app/demos`） | 通过 |

## 后续

- Stage 13：自动化测试、部署和文档
