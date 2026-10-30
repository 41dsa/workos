# 任务记录：Stage 8 Business Object / Integration

- 日期：2026-10-31
- 阶段：Stage 8
- 状态：已完成

## 本次完成内容

### 数据模型

- `business_objects`
- `integrations`

迁移：`alembic/versions/20261031_0006_stage8_business_integration.py`

### Adapters

- `adapters/erp/mock.py`
- `adapters/crm/mock.py`
- `adapters/oa/mock.py`
- `adapters/enterprise/mock_tools.py`：有 Session 时优先读 Business Object

### 服务

- `BusinessObjectService`：list/get/upsert/relations/search_for_context
- `IntegrationService`：CRUD + test/sync/disconnect → Adapter → upsert BO

### API

```http
GET /business-objects
GET /business-objects/{id}
GET /business-objects/{id}/relations
GET /customers|/products|/orders|/suppliers|/projects|/tickets

GET/POST /integrations
GET/PUT /integrations/{id}
POST /integrations/{id}/test|sync|disconnect
```

### Seed

- Mock ERP / CRM / OA Integrations
- 客户 4、产品 4、供应商 4、订单 4（含 ACME、X100、SO-10291）

### 前端

- `/app/business`
- `/app/integrations`

## 验收

| 项 | 结果 |
| --- | --- |
| Alembic 0006 | 通过 |
| Business seed | 通过 |
| `test_business_api` | 通过 |
| 询盘 Task 回归 | 通过 |

## 后续

- Stage 9：Workflow、Event Engine
