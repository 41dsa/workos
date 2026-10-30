# Deployment

## 依赖服务端口

| 服务 | 容器内 | 本机 |
| --- | --- | --- |
| Postgres | 5432 | 5433 |
| Redis | 6379 | 6380 |
| MinIO | 9000/9001 | 9000/9001 |
| API | 8000 | 8002 |
| Web | 3000 | 3000 |

## 一键启动

```bash
cp .env.example .env
docker compose up -d postgres redis minio
# 等待 healthy 后
uv sync
uv run alembic upgrade head
uv run python -m scripts.seed

# API
uv run uvicorn apps.api.app.main:app --reload --host 0.0.0.0 --port 8002

# Web
cd apps/web && npm install && npm run dev
```

打开：`http://localhost:3000`  
健康检查：`http://localhost:8002/api/v1/health`

## 全栈 Compose

```bash
docker compose up -d --build
```

API 容器启动时执行 `infra/docker/api-entrypoint.sh`：`alembic upgrade head` → 可选 seed → uvicorn。

首次全栈建议：

```bash
SEED_ON_START=1 docker compose up -d --build
```

## 环境变量

见 `.env.example`。Compose 内 API 使用服务名 `postgres` / `redis` / `minio`，覆盖本机 URL。

## 验收 Demo

1. 登录 `allen` / `WorkOS@2026`
2. 打开「业务演示」`/app/demos`
3. 跑 `inquiry`（一键含审批）、`supplier-risk`、`knowledge-qa`
4. 在 Task / Approval / Observability 核对 Trace 与审计

## 测试

```bash
make test          # unit + 可用时的 integration
make test-unit     # 仅单测
make test-demo     # Demo API 集成测（需 Postgres）
```
