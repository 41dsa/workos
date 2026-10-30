# 任务记录：Stage 6 Runtime Gateway

- 日期：2026-10-31
- 阶段：Stage 6
- 状态：已完成

## 本次完成内容

### Adapters

- `adapters/runtime/protocol.py`：`RuntimeAdapter` Protocol、`RuntimeConfig`、`RuntimeResult`
- `MockRuntimeAdapter`：本地可完整执行
- `BaseHttpRuntimeAdapter`：共享 HTTP 骨架
- `DifyRuntimeAdapter` / `CozeRuntimeAdapter` / `N8nRuntimeAdapter` / `LangGraphRuntimeAdapter` / `CustomRuntimeAdapter`

### Gateway

- `services/runtime_gateway/gateway.py`
- 业务代码经 Gateway 调用，禁止直连 Provider
- `mock://` endpoint 自动路由 MockRuntime

### API

```http
GET  /api/v1/runtimes
GET  /api/v1/runtimes/{id}
POST /api/v1/runtimes/{id}/health
POST /api/v1/runtimes/{id}/execute
```

### TaskEngine

- Agent 绑定 `runtime_id` 时，`reasoning` / `retrieval` 步骤经 RuntimeGateway 执行

### Seed

- `mock-runtime`（active）
- `dify-runtime` / `coze-runtime` / `n8n-runtime` / `langgraph-runtime`（disconnected，Adapter 就绪）

### 前端

- `/app/runtimes`：列表、健康检查、Mock 试跑

## 验收

| 项 | 结果 |
| --- | --- |
| Seed runtimes | 通过 |
| `test_runtime_gateway` | 通过 |
| `test_runtime_api` | 通过 |
| 询盘 Task/Approval 回归 | 通过 |

## 后续

- Stage 7：Context Fabric、Knowledge
