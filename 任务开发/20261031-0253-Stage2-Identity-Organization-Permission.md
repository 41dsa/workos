# 任务记录：Stage 2 Identity / Organization / Permission

- 日期：2026-10-31
- 阶段：Stage 2
- 状态：已完成

## 本次完成内容

### 数据模型与迁移

新增表：

- `organizations`
- `departments`
- `users`（含 `password_hash`，供登录鉴权）
- `roles`
- `permissions`
- `user_roles`
- `role_permissions`

Alembic 迁移：`alembic/versions/20261031_0001_stage2_identity_organization.py`

### 领域与应用层

- Domain：`domain/identity`、`domain/organization`
- Repository / Mapper：identity & organization
- Service：`IdentityService`、`OrganizationService`
- Security：JWT 签发校验；密码哈希改为直接使用 `bcrypt`（规避 passlib 与 bcrypt5 不兼容）

### API

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/v1/auth/login` | 登录发 Token |
| GET | `/api/v1/auth/me` | 当前用户 |
| POST | `/api/v1/auth/check-permission` | 权限检查 |
| GET | `/api/v1/users` | 用户列表（需 `user:read`） |
| GET | `/api/v1/users/{id}` | 用户详情 |
| GET | `/api/v1/roles` | 角色列表 |
| GET | `/api/v1/permissions` | 权限列表 |
| GET | `/api/v1/organizations` | 组织列表 |
| GET | `/api/v1/organizations/{id}` | 组织详情 |
| GET | `/api/v1/departments` | 部门列表 |

### Seed

```bash
uv run python -m scripts.seed
```

- 组织：Enterprise AI WorkOS Demo
- 部门：销售部 / 运营部
- 角色：admin / manager / employee / auditor / ai_operator
- 用户：allen、zhangmin、wangwei、lina、chenyu
- 默认密码：`WorkOS@2026`

### 基础设施调整

- Postgres 宿主机端口改为 `5433`
- Redis 宿主机端口改为 `6380`
- 同步更新 `.env.example` / settings / alembic.ini

## 验收结果

| 项 | 结果 |
|---|---|
| `alembic upgrade head` | 通过 |
| `python -m scripts.seed` | 通过 |
| `tests/unit/test_permission.py` | 通过 |
| `tests/integration/test_auth_api.py` | 通过（登录、me、员工无 user:read → 403） |

## 后续

- Stage 3：Agent / Skill / Tool
