# API

前缀：`/api/v1`

统一成功响应：

```json
{
  "success": true,
  "data": {},
  "error": null,
  "request_id": "req_xxx"
}
```

鉴权：`Authorization: Bearer <jwt>`（登录 `POST /auth/login`）。

## 身份与组织

| Method | Path | 说明 |
| --- | --- | --- |
| POST | `/auth/login` | 登录 |
| GET | `/auth/me` | 当前用户 |
| POST | `/auth/check-permission` | 权限检查 |
| GET | `/users` `/users/{id}` | 用户 |
| GET | `/roles` `/permissions` | 角色权限 |
| GET | `/organizations` `/departments` | 组织部门 |

## Agent 平台

| Method | Path | 说明 |
| --- | --- | --- |
| GET/POST | `/agents` | 列表 / 创建 |
| GET | `/agents/{id}` `/agents/{id}/versions` | 详情 / 版本 |
| POST | `/agents/{id}/publish` `/pause` | 发布 / 暂停 |
| GET | `/skills` `/tools` | Skill / Tool |
| GET | `/runtimes` | Runtime 列表 |
| POST | `/runtimes/{id}/health` `/execute` | 健康检查 / 执行 |

## Task / Approval

| Method | Path | 说明 |
| --- | --- | --- |
| GET/POST | `/tasks` | 列表 / 创建（`auto_start`） |
| GET | `/tasks/{id}` | 详情 |
| POST | `/tasks/{id}/pause\|resume\|cancel\|retry` | 控制 |
| GET | `/tasks/{id}/executions` `/timeline` | 执行与时间线 |
| GET | `/tasks/{id}/events` | SSE 实时事件（可用 `?access_token=`） |
| GET | `/approvals` `/approvals/{id}` | 审批 |
| POST | `/approvals/{id}/approve\|reject\|modify\|delegate` | 审批动作 |
| GET | `/policies` | 策略 |

## Knowledge / Context

| Method | Path | 说明 |
| --- | --- | --- |
| GET/POST | `/knowledge` | 知识空间 |
| POST | `/knowledge/{id}/documents` `/search` `/reindex` | 文档与检索 |
| POST | `/context/build` | 构建执行上下文 |

## Business / Integration

| Method | Path | 说明 |
| --- | --- | --- |
| GET | `/business-objects` `/{id}` `/{id}/relations` | 业务对象 |
| GET | `/customers` `/products` `/orders` `/suppliers` `/projects` `/tickets` | 类型快捷入口 |
| GET/POST | `/integrations` | 集成 |
| POST | `/integrations/{id}/test\|sync\|disconnect` | 连接与同步 |

## Workflow / Event

| Method | Path | 说明 |
| --- | --- | --- |
| GET/POST | `/workflows` | 工作流 |
| POST | `/workflows/{id}/run` | 手动运行 |
| GET | `/workflow-runs` `/{id}` | 运行记录 |
| GET/POST | `/events` | 企业事件 |
| GET/POST/PUT | `/event-subscriptions` | 订阅 |

## Observability / Audit / Demo

| Method | Path | 说明 |
| --- | --- | --- |
| GET | `/observability/metrics` `/traces` `/traces/{id}` | 指标与 Trace |
| POST | `/observability/traces/rebuild/{task_id}` | 从 Task 重建 Trace |
| GET | `/audit-logs` | 审计（只读） |
| GET | `/demos` `/{code}` | Demo 目录 |
| POST | `/demos/{code}/run` | 跑 Demo（`auto_approve` 可选） |

## Demo codes

- `inquiry` — ACME 500 台 X100 询盘
- `supplier-risk` — Supplier A 延期 → Workflow → SCM → OA
- `knowledge-qa` — X100 售后政策问答
