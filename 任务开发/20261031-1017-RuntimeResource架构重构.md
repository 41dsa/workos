# Runtime ≠ Workflow 架构重构

## 审查后改造

- Runtime 负责连接 / Credential / Capability / Health / Config / Test / Observability
- 新增 RuntimeResource、RuntimeExecution；provider 专有字段进 `runtimes.config`
- 试跑归为 Runtime Test；统一 RuntimeResult（execution_id + provider_ref）
- 前端按 Connection / Resources / Test / 观测 分区，不做 Workflow 编辑器
- 保留 Dify `/v1/workflows/run` 真实调用与默认 Resource 兼容旧 execute

## 验收

- alembic `20261031_0009`
- `pytest tests/unit/test_runtime_gateway.py tests/integration/test_runtime_api.py`：10 passed
