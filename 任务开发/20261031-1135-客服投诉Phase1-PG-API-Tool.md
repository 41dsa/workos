# AI 客服投诉处理 — Phase 1：PostgreSQL → Business API → Tool

## 目标

建立真实可查询的客服业务数据环境，不含 Agent / Dify Workflow / Risk / Approval / 复杂前端。

## 交付物

### 数据库

- Alembic：`alembic/versions/20261031_0010_customer_service_tables.py`
- 表：`customers` / `orders` / `logistics` / `tickets` / `ticket_messages`
- Models：`infrastructure/db/models/customer_service.py`
- Seed：`scripts/seed_customer_service.py`（已接入 `scripts/seed.py`）

### Domain / Service / Repository

- `domain/customer_service/entities.py`
- `infrastructure/db/repositories/customer_service_repository.py`
- `services/customer_service/service.py`
- `services/customer_service/tools.py`

### API

- `apps/api/app/api/v1/business.py`
- 路由前缀：`/api/v1/business`

### Tool 注册与调用链

- Tool 代码：`query_customer` / `query_order` / `query_logistics` / `create_ticket` / `reply_customer`
- 调用链：`execute_mock_tool` → `execute_customer_service_tool` → `CustomerServiceService` → `CustomerServiceRepository` → PostgreSQL
- Tool **不**直接访问数据库

### 测试

- `tests/unit/test_customer_service_repository.py`
- `tests/unit/test_customer_service_tools.py`
- `tests/integration/test_customer_service_api.py`

## 测试数据

| 实体 | 关键字段 |
|------|----------|
| 客户 | CUS10001 / 张三 / VIP |
| 订单 | SO20261030001 / CUS10001 / 智能电热水壶 X100 / SF123456789 |
| 物流 | SF123456789 / 顺丰速运 / stalled / 杭州转运中心 / stalled_days=3 |

## 验收结果

```text
10 passed
```

- `query_order("SO20261030001")` → order_id / customer_id / tracking_no 正确
- `query_logistics("SF123456789")` → stalled / 杭州转运中心 / stalled_days=3 正确

## 下一阶段（未实现）

将上述 Tool 接入 Dify Runtime：在 Dify Workflow 中配置 HTTP / OpenAPI Tool 指向 WorkOS Business API，或通过 Runtime Gateway 的 Tool Mesh 把 Dify tool call 路由到 `query_*` / `create_ticket` / `reply_customer`；再叠加 Risk / Approval 与客服 Agent。
