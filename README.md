# Enterprise AI WorkOS

企业级 AI Agent 智能提效与业务自动化中台。

> AI 能够调用企业系统、执行任务、等待审批、恢复执行并留下完整审计链路。

## 文档

| 文档 | 说明 |
| --- | --- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 分层与执行链 |
| [API.md](API.md) | HTTP 契约 |
| [DATABASE.md](DATABASE.md) | Schema / 迁移 / Seed |
| [AGENT.md](AGENT.md) | Agent / Skill / Tool / Plan |
| [SECURITY.md](SECURITY.md) | 鉴权、风险、审计 |
| [DEPLOYMENT.md](DEPLOYMENT.md) | 本地与 Compose 部署 |
| [产品设计](docs/Enterprise_AI_WorkOS_产品设计文档.md) | 产品基线 |
| [开发规范](docs/Enterprise_AI_WorkOS_Cursor开发总规范.md) | 工程规范（AGENTS.md 同源） |

## 技术栈

| 层 | 技术 |
|---|---|
| Web | Next.js, TypeScript, Tailwind CSS, TanStack Query, Zustand |
| API | FastAPI, Pydantic, SQLAlchemy 2, Alembic |
| Data | PostgreSQL + pgvector, Redis, MinIO |
| Queue | Celery（经 `TaskQueue` 抽象） |
| Runtime | Mock / Dify / Coze / n8n / LangGraph Adapters |
| Enterprise | Mock ERP / CRM / OA Tool Mesh |

## 快速开始

```bash
cp .env.example .env
make up                 # postgres redis minio
uv sync
make migrate
make seed
make api                # :8002
# 另开终端
make web                # :3000
```

打开 `http://localhost:3000`，登录 `allen` / `WorkOS@2026`，进入 **业务演示** 跑三条 E2E Demo。

全栈：

```bash
SEED_ON_START=1 docker compose up -d --build
```

## 端口

| 服务 | 本机端口 |
| --- | --- |
| Web | 3000 |
| API | 8002 |
| Postgres | 5433 |
| Redis | 6380 |
| MinIO | 9000 / 9001 |

## 工程结构

```text
apps/web          Next.js 前端
apps/api          FastAPI 入口
domain/           领域模型
services/         应用服务（Task / Policy / Demo / …）
adapters/         Runtime / ERP / CRM / OA
infrastructure/   DB / Redis / Security / Config
packages/         schemas / sdk / ui
infra/docker      Dockerfile 与 entrypoint
docs/             产品与索引文档
任务开发/         阶段交付记录
```

## 测试

```bash
make test-unit
make test              # 需本机 Postgres（5433）已 seed
make smoke             # 需 API 已启动
```

CI：`.github/workflows/ci.yml`（unit + web build）。

## 实施阶段

见 `.cursor/rules/implementation-plan.mdc`。Stage 1–13 均已完成。
