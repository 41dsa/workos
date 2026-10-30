# Database

引擎：PostgreSQL 16（`pgvector/pgvector:pg16`）。迁移：Alembic。

本地端口映射：`localhost:5433 → 5432`。

## 迁移

```bash
uv run alembic upgrade head
```

版本：

| Revision | Stage |
| --- | --- |
| `20261031_0001` | Identity / Organization / Permission |
| `20261031_0002` | Agent / Skill / Tool / Runtime |
| `20261031_0003` | Task / Execution / ToolCall |
| `20261031_0004` | Policy / Approval |
| `20261031_0005` | Documents / Chunks / Memories |
| `20261031_0006` | Business Objects / Integrations |
| `20261031_0007` | Workflows / Events / Subscriptions |
| `20261031_0008` | Audit Logs / Traces / Spans |

## 核心表

- Identity：`users` `organizations` `departments` `roles` `permissions` `user_roles` `role_permissions`
- Agent：`agents` `agent_versions` `skills` `tools` `runtimes` `models` 及绑定表
- Task：`tasks` `task_executions` `tool_calls`
- Governance：`policies` `approvals`
- Knowledge：`knowledge_spaces` `documents` `document_chunks` `memories`
- Business：`business_objects` `integrations`
- Automation：`workflows` `workflow_runs` `enterprise_events` `event_subscriptions`
- Observability：`audit_logs` `traces` `trace_spans`

## Seed

```bash
uv run python -m scripts.seed
```

顺序：Identity → Agent Platform → Policies → Tasks → Knowledge → Business → Workflows → Observability。

默认管理员：`allen` / `WorkOS@2026`。
