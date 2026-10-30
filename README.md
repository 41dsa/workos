# Enterprise AI WorkOS

企业级 AI Agent 智能提效与业务自动化中台。

> AI 能够调用企业系统、执行任务、等待审批、恢复执行并留下完整审计链路。

## 文档

- [产品设计文档](docs/Enterprise_AI_WorkOS_产品设计文档.md)
- [Cursor 开发总规范](docs/Enterprise_AI_WorkOS_Cursor开发总规范.md)
- [开发索引](docs/CURSOR_QUICK_INDEX.md)
- [交互原型](docs/Enterprise_AI_WorkOS_交互原型.html)

## 技术栈

| 层 | 技术 |
|---|---|
| Web | Next.js, TypeScript, Tailwind CSS, TanStack Query, Zustand |
| API | FastAPI, Pydantic, SQLAlchemy 2, Alembic |
| Data | PostgreSQL, Redis, MinIO |
| Queue | Celery (via `TaskQueue` port) |
| Runtime | Mock / Dify / Coze / n8n / LangGraph adapters |

## 本地启动

```bash
cp .env.example .env
docker compose up -d postgres redis minio
uv run alembic upgrade head
uv run python -m scripts.seed
```

> Postgres 映射本机 `5433`，Redis 映射本机 `6380`（避免与其他本地实例冲突）。

### API（本地开发）

```bash
uv sync
uv run uvicorn apps.api.app.main:app --reload --port 8002
```

> 注意：本机若已有其他服务占用 `8000`，WorkOS API 默认使用 **8002**。

- Health: `http://localhost:8002/api/v1/health`
- Login: `POST /api/v1/auth/login`（种子用户 `allen` / `WorkOS@2026`）
- Me: `GET /api/v1/auth/me`（Bearer Token）
- Agents: `GET /api/v1/agents`（需登录；含 Sales/Finance 等 9 个种子 Agent）
- Skills / Tools: `GET /api/v1/skills`、`GET /api/v1/tools`
- Tasks: `POST /api/v1/tasks`（Sales 询盘会跑到 `WAITING_APPROVAL`）
- Approvals: `GET /api/v1/approvals`，`POST /api/v1/approvals/{id}/approve` 后任务继续完成


### Web

```bash
cd apps/web
npm install
npm run dev
```

Open: `http://localhost:3000`

### 全栈 Compose

```bash
docker compose up -d
```

## 工程结构

```text
apps/web          Next.js 前端
apps/api          FastAPI 入口
domain/           领域模型与端口
services/         应用服务（Router/Planner/Engines）
adapters/         Runtime / ERP / CRM / Queue / Observability
infrastructure/   DB / Redis / Security / Config
packages/         schemas / sdk / ui
docs/             产品与工程文档
```

## 实施阶段

见 `.cursor/rules/implementation-plan.mdc`（13 阶段）。当前：Stage 1 基础工程。
