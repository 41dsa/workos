# Security

## 认证

- JWT（`JWT_SECRET` / `JWT_ALGORITHM` / `JWT_EXPIRE_MINUTES`）
- 登录写 Audit：`auth.login`
- SSE 支持 `Authorization` 头或 `?access_token=`（EventSource 限制）

## 授权

- RBAC：`resource:action`（如 `task:write`、`audit:read`）
- API 层 `identity_service.require_permission`
- Context Fabric：进入上下文的数据必须通过 User ∩ Agent ∩ Object ∩ Data Policy

## 风险与审批

- Tool / Step 绑定 `risk_level`（R0–R5）
- 对外发送（R4）与财务类（R5）强制或默认审批
- 等待审批时禁止用 `resume` 绕过，必须走 Approval API

## 密钥与凭证

- 环境变量见 `.env.example`
- Integration `credential_id` 仅保存引用，禁止明文落业务表
- Secret 不进日志；Prompt / Audit 对敏感字段脱敏（架构要求，持续加固）

## 审计

- 登录、Agent 变更、Tool 执行、审批、集成同步、敏感 BO 读取等写入 `audit_logs`
- Audit **不可**被普通业务管理员删除（服务层只增不删）

## 其他基线

- Request ID 贯穿响应与日志
- CORS 通过 `CORS_ORIGINS` 配置
- 写操作支持幂等设计目标（`Idempotency-Key`，后续可按接口加固）
