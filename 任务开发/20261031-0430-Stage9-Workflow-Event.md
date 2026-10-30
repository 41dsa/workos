# 任务记录：Stage 9 Workflow / Event Engine

- 日期：2026-10-31
- 阶段：Stage 9
- 状态：已完成

## 本次完成内容

### 数据模型

- `workflows`
- `workflow_runs`
- `enterprise_events`
- `event_subscriptions`

迁移：`alembic/versions/20261031_0007_stage9_workflow_event.py`

### 服务

- `WorkflowEngine`：工作流 CRUD、start_run；步骤类型 `agent_task` / `notify`
- `EventEngine`：事件发布、订阅匹配、分发到 Workflow

### API

```http
GET/POST /workflows
GET /workflows/{id}
POST /workflows/{id}/run
GET /workflow-runs
GET /workflow-runs/{id}

GET/POST /events
GET /events/{id}
GET/POST /event-subscriptions
PUT /event-subscriptions/{id}
```

### Demo 链路

```text
ERP erp.supplier.delayed
→ Subscription
→ supplier-delay-risk Workflow
→ SCM Agent Task
→ 通知采购
```

### 前端

- `/app/automation/workflows`：工作流 / 订阅 / 事件列表 + 模拟延期按钮

## 验收

| 项 | 结果 |
| --- | --- |
| Alembic 0007 | 通过 |
| Workflow seed | 通过 |
| `test_workflow_event_api` | 通过 |

## 后续

- Stage 10：Observability、Audit
