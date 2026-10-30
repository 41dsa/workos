# Enterprise AI WorkOS
# Cursor 开发总规范
## 数据库 Schema + API 契约 + 前端实现规范 + Agent 执行引擎 + Mock 数据

> 目标：将 Enterprise AI WorkOS 产品设计直接转化为可执行的工程开发规范。
>
> 重要：这不是产品 MVP 方案，也不是 V1/V2/V3 迭代方案。它描述的是最终产品架构。开发时可以先以模块化单体运行，但必须保持领域边界、接口边界和数据模型边界。

---

# 1. Cursor 总任务

你需要实现一个企业级 AI Agent 智能提效与业务自动化中台：

**Enterprise AI WorkOS**

核心目标：

```text
User
 ↓
Workspace / Copilot
 ↓
Agent Router
 ↓
Agent
 ↓
Planner
 ↓
Context Fabric
 ↓
Skill
 ↓
Tool
 ↓
Policy / Risk
 ↓
Human Approval
 ↓
Enterprise System
 ↓
Task Result
 ↓
Memory / Audit / Trace
```

系统不是聊天机器人。

系统必须能够让 AI：

- 获取企业上下文
- 理解企业业务对象
- 选择正确 Agent
- 制定任务计划
- 调用 Skill
- 调用 Tool
- 操作企业系统
- 判断风险
- 请求人工审批
- 继续执行
- 保存执行结果
- 产生 Trace
- 写入 Audit Log

---

# 2. 强制工程原则

## 2.1 禁止事项

禁止：

- 把整个系统实现成 Chat UI
- 把 Dify 作为整个后端
- 把 Agent / Skill / Tool / Workflow 混成一个实体
- 在 React 页面直接写业务逻辑
- 页面直接访问数据库
- 页面直接调用 Dify / Coze / n8n
- Agent 直接调用第三方系统 API
- 跳过 Permission
- 跳过 Risk Policy
- 跳过 Approval
- 删除产品设计中的业务模块
- 为了“方便开发”删除 Task / Execution / Trace
- 使用大量 any
- 把所有逻辑放在一个 service.py
- 用假数据替代真实领域模型

## 2.2 必须遵守

所有请求必须经过：

```text
API
 ↓
Application Service
 ↓
Domain
 ↓
Infrastructure Adapter
```

AI调用必须经过：

```text
Agent
 ↓
Skill
 ↓
Tool
 ↓
Policy
 ↓
Adapter
```

---

# 3. 推荐代码仓库

```text
enterprise-ai-workos/
│
├── apps/
│   ├── web/
│   └── api/
│
├── services/
│   ├── agent_router/
│   ├── task_engine/
│   ├── workflow_engine/
│   ├── event_engine/
│   ├── context_service/
│   ├── knowledge_service/
│   ├── policy_service/
│   ├── approval_service/
│   ├── integration_service/
│   ├── runtime_gateway/
│   └── observability_service/
│
├── domain/
│   ├── identity/
│   ├── organization/
│   ├── agent/
│   ├── skill/
│   ├── tool/
│   ├── task/
│   ├── workflow/
│   ├── event/
│   ├── knowledge/
│   ├── business_object/
│   ├── approval/
│   ├── policy/
│   └── audit/
│
├── adapters/
│   ├── dify/
│   ├── coze/
│   ├── n8n/
│   ├── langgraph/
│   ├── mcp/
│   ├── erp/
│   ├── crm/
│   └── oa/
│
├── packages/
│   ├── schemas/
│   ├── sdk/
│   └── ui/
│
├── infra/
│   ├── docker/
│   ├── postgres/
│   ├── redis/
│   └── observability/
│
└── docs/
```

第一阶段可以采用模块化单体：

```text
FastAPI
 ├── Domain Modules
 ├── Application Services
 ├── Integration Adapters
 └── Background Workers
```

但禁止模块之间直接依赖数据库表。

---

# 4. 技术基线

## Frontend

- Next.js
- TypeScript
- Tailwind CSS
- shadcn/ui
- React Query / TanStack Query
- Zustand
- React Hook Form
- Zod

## Backend

- Python
- FastAPI
- Pydantic
- SQLAlchemy 2
- Alembic

## Data

- PostgreSQL
- pgvector
- Redis
- Object Storage

## Async

推荐抽象：

```text
TaskQueue
```

实现可以使用：

- Redis + Celery
- RabbitMQ
- Temporal

不要让业务代码依赖具体 Queue 产品。

## AI Runtime

统一 Adapter：

- Dify
- Coze
- n8n
- LangGraph
- Custom

Dify 适合作为 Agentic Workflow / RAG / Agent runtime；其官方项目同时提供模型、Workflow、RAG、Agent 和 API 能力。citeturn0search3turn0search4

LangGraph适合作为长生命周期、有状态、需要持久化和 Human-in-the-loop 的 Agent Runtime。citeturn0search0turn0search7

n8n适合作为 Workflow Automation Runtime / Integration Runtime。其当前项目定位包含 AI workflow、human approvals、observability 和大量 integrations。citeturn0search8turn0search10

Langfuse用于 LLM/Agent Trace、Token、Latency、Cost、Evaluation 等 AI Observability。citeturn0search12turn0search6

---

# 5. PostgreSQL 数据模型

## 5.1 users

```sql
CREATE TABLE users (
  id UUID PRIMARY KEY,
  username VARCHAR(100) NOT NULL UNIQUE,
  display_name VARCHAR(100) NOT NULL,
  email VARCHAR(255),
  avatar_url TEXT,
  status VARCHAR(20) NOT NULL DEFAULT 'active',
  organization_id UUID,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## 5.2 organizations

```sql
CREATE TABLE organizations (
  id UUID PRIMARY KEY,
  name VARCHAR(200) NOT NULL,
  code VARCHAR(100) UNIQUE,
  parent_id UUID,
  status VARCHAR(20) NOT NULL DEFAULT 'active',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## 5.3 roles

```sql
CREATE TABLE roles (
  id UUID PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  code VARCHAR(100) NOT NULL UNIQUE,
  description TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## 5.4 permissions

```sql
CREATE TABLE permissions (
  id UUID PRIMARY KEY,
  resource VARCHAR(100) NOT NULL,
  action VARCHAR(50) NOT NULL,
  scope JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## 5.5 agents

```sql
CREATE TABLE agents (
  id UUID PRIMARY KEY,
  name VARCHAR(200) NOT NULL,
  code VARCHAR(100) NOT NULL UNIQUE,
  description TEXT,
  goal TEXT NOT NULL,
  role TEXT,
  department_id UUID,
  runtime_id UUID,
  status VARCHAR(20) NOT NULL DEFAULT 'draft',
  current_version INTEGER NOT NULL DEFAULT 1,
  created_by UUID NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## 5.6 agent_versions

```sql
CREATE TABLE agent_versions (
  id UUID PRIMARY KEY,
  agent_id UUID NOT NULL,
  version INTEGER NOT NULL,
  model_id UUID,
  system_prompt TEXT,
  config JSONB NOT NULL DEFAULT '{}',
  status VARCHAR(20) NOT NULL DEFAULT 'draft',
  created_by UUID NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(agent_id, version)
);
```

## 5.7 skills

```sql
CREATE TABLE skills (
  id UUID PRIMARY KEY,
  name VARCHAR(200) NOT NULL,
  code VARCHAR(100) NOT NULL UNIQUE,
  description TEXT,
  input_schema JSONB NOT NULL,
  output_schema JSONB NOT NULL,
  risk_level VARCHAR(10) NOT NULL DEFAULT 'R1',
  status VARCHAR(20) NOT NULL DEFAULT 'active',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## 5.8 tools

```sql
CREATE TABLE tools (
  id UUID PRIMARY KEY,
  name VARCHAR(200) NOT NULL,
  code VARCHAR(100) NOT NULL UNIQUE,
  type VARCHAR(30) NOT NULL,
  description TEXT,
  input_schema JSONB NOT NULL,
  output_schema JSONB NOT NULL,
  endpoint TEXT,
  credential_id UUID,
  risk_level VARCHAR(10) NOT NULL DEFAULT 'R1',
  timeout_ms INTEGER NOT NULL DEFAULT 30000,
  retry_policy JSONB NOT NULL DEFAULT '{}',
  enabled BOOLEAN NOT NULL DEFAULT true,
  version INTEGER NOT NULL DEFAULT 1,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

Tool type：

```text
mcp
api
webhook
database
rpa
dify
coze
n8n
custom
```

## 5.9 tasks

```sql
CREATE TABLE tasks (
  id UUID PRIMARY KEY,
  title VARCHAR(300) NOT NULL,
  description TEXT,
  agent_id UUID,
  user_id UUID NOT NULL,
  status VARCHAR(30) NOT NULL,
  risk_level VARCHAR(10),
  input JSONB,
  output JSONB,
  current_step VARCHAR(200),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  started_at TIMESTAMPTZ,
  completed_at TIMESTAMPTZ,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

状态：

```text
CREATED
QUEUED
RUNNING
WAITING_APPROVAL
PAUSED
RETRYING
COMPLETED
FAILED
CANCELLED
```

## 5.10 task_executions

```sql
CREATE TABLE task_executions (
  id UUID PRIMARY KEY,
  task_id UUID NOT NULL,
  attempt INTEGER NOT NULL DEFAULT 1,
  status VARCHAR(30) NOT NULL,
  plan JSONB,
  context JSONB,
  result JSONB,
  error JSONB,
  started_at TIMESTAMPTZ,
  completed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## 5.11 approvals

```sql
CREATE TABLE approvals (
  id UUID PRIMARY KEY,
  task_id UUID NOT NULL,
  execution_id UUID,
  action_type VARCHAR(100) NOT NULL,
  risk_level VARCHAR(10) NOT NULL,
  reason TEXT NOT NULL,
  proposed_action JSONB NOT NULL,
  impact JSONB,
  status VARCHAR(20) NOT NULL DEFAULT 'pending',
  approver_id UUID,
  comment TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  decided_at TIMESTAMPTZ
);
```

## 5.12 policies

```sql
CREATE TABLE policies (
  id UUID PRIMARY KEY,
  name VARCHAR(200) NOT NULL,
  type VARCHAR(30) NOT NULL,
  rules JSONB NOT NULL,
  enabled BOOLEAN NOT NULL DEFAULT true,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

Policy type：

```text
permission
risk
approval
model
tool
data
agent
```

## 5.13 business_objects

```sql
CREATE TABLE business_objects (
  id UUID PRIMARY KEY,
  object_type VARCHAR(50) NOT NULL,
  source_system VARCHAR(50),
  source_id VARCHAR(200),
  name VARCHAR(300),
  data JSONB NOT NULL DEFAULT '{}',
  owner_id UUID,
  organization_id UUID,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(object_type, source_system, source_id)
);
```

对象类型：

```text
employee
customer
product
order
supplier
project
contract
ticket
opportunity
campaign
invoice
shipment
```

## 5.14 knowledge_spaces

```sql
CREATE TABLE knowledge_spaces (
  id UUID PRIMARY KEY,
  name VARCHAR(200) NOT NULL,
  description TEXT,
  visibility VARCHAR(30) NOT NULL DEFAULT 'internal',
  permission_policy_id UUID,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## 5.15 documents

```sql
CREATE TABLE documents (
  id UUID PRIMARY KEY,
  knowledge_space_id UUID NOT NULL,
  name VARCHAR(300) NOT NULL,
  source_type VARCHAR(50),
  source_uri TEXT,
  mime_type VARCHAR(100),
  size_bytes BIGINT,
  status VARCHAR(30) NOT NULL DEFAULT 'processing',
  metadata JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## 5.16 memories

```sql
CREATE TABLE memories (
  id UUID PRIMARY KEY,
  user_id UUID,
  agent_id UUID,
  scope VARCHAR(30) NOT NULL,
  content TEXT NOT NULL,
  metadata JSONB,
  importance FLOAT,
  expires_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## 5.17 integrations

```sql
CREATE TABLE integrations (
  id UUID PRIMARY KEY,
  name VARCHAR(200) NOT NULL,
  type VARCHAR(50) NOT NULL,
  provider VARCHAR(100) NOT NULL,
  config JSONB NOT NULL DEFAULT '{}',
  credential_id UUID,
  status VARCHAR(30) NOT NULL DEFAULT 'disconnected',
  last_sync_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## 5.18 audit_logs

```sql
CREATE TABLE audit_logs (
  id UUID PRIMARY KEY,
  actor_type VARCHAR(30) NOT NULL,
  actor_id UUID,
  action VARCHAR(100) NOT NULL,
  resource_type VARCHAR(100),
  resource_id UUID,
  before_data JSONB,
  after_data JSONB,
  metadata JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

---

# 6. Entity关系

核心：

```text
Organization
 └── User
      └── Agent
           ├── AgentVersion
           ├── Skill
           │    └── Tool
           ├── Knowledge
           ├── Runtime
           ├── Policy
           └── Permission

User
 └── Task
      └── TaskExecution
           ├── Plan
           ├── ToolCall
           ├── Approval
           └── Trace
```

---

# 7. Risk Engine

定义：

```python
class RiskLevel(str, Enum):
    R0 = "R0"
    R1 = "R1"
    R2 = "R2"
    R3 = "R3"
    R4 = "R4"
    R5 = "R5"
```

规则：

```text
R0:
公共知识读取
→ 自动执行

R1:
内部信息查询
→ 自动执行

R2:
内容生成
→ 自动执行

R3:
业务数据修改
→ 权限检查

R4:
对外发送
→ 默认人工审批

R5:
财务 / 合同 / 付款 / 核心数据
→ 强制审批
```

Policy Service接口：

```python
class PolicyService:

    def check_permission(
        self,
        user,
        agent,
        tool,
        business_object
    ) -> PolicyDecision:
        ...

    def evaluate_risk(
        self,
        action
    ) -> RiskDecision:
        ...

    def require_approval(
        self,
        risk_decision
    ) -> bool:
        ...
```

---

# 8. Agent执行引擎

核心接口：

```python
class AgentExecutor:

    async def execute(
        self,
        agent_id: str,
        task_id: str,
        input_data: dict,
        user_context: dict
    ) -> ExecutionResult:
        ...
```

执行流程：

```python
async def execute_agent(request):

    context = await context_service.build(request)

    agent = await agent_service.get(request.agent_id)

    policy_service.check_agent_access(
        request.user,
        agent
    )

    plan = await planner.create_plan(
        agent=agent,
        context=context,
        input=request.input
    )

    for step in plan.steps:

        if step.requires_context:
            context = await context_service.enrich(
                context,
                step
            )

        if step.type == "skill":
            result = await skill_engine.execute(
                step,
                context
            )

        if step.type == "tool":
            result = await tool_engine.execute(
                step,
                context
            )

        risk = policy_service.evaluate_risk(result.action)

        if risk.requires_approval:
            approval = await approval_service.create(
                task=task,
                action=result.action,
                risk=risk
            )

            await task_engine.wait_for_approval(
                task,
                approval
            )

            approval_result = await approval_service.wait(
                approval
            )

            if approval_result.rejected:
                return TaskResult.rejected()

        context = context.merge(result)

    return await task_engine.complete(task, context)
```

---

# 9. Planner数据结构

```typescript
type PlanStep = {
  id: string
  title: string
  type: "reasoning" | "retrieval" | "skill" | "tool" | "approval"
  dependencies: string[]
  status:
    | "pending"
    | "running"
    | "waiting"
    | "completed"
    | "failed"
  input?: unknown
  output?: unknown
  riskLevel?: RiskLevel
}
```

Plan：

```typescript
type ExecutionPlan = {
  id: string
  taskId: string
  steps: PlanStep[]
  status: "draft" | "running" | "completed" | "failed"
}
```

---

# 10. Skill Engine

Skill必须是业务能力，而不是简单API。

错误：

```text
查询ERP库存
```

正确：

```text
判断客户询盘是否可以报价
```

Skill内部：

```text
查询客户
+
查询产品
+
查询库存
+
查询价格
+
查询合同
+
判断价格权限
+
生成报价建议
```

Skill API：

```http
GET /api/v1/skills
POST /api/v1/skills
GET /api/v1/skills/{id}
PUT /api/v1/skills/{id}
POST /api/v1/skills/{id}/test
POST /api/v1/skills/{id}/publish
```

---

# 11. Tool Engine

Tool只负责执行外部能力。

统一接口：

```python
class ToolExecutor:

    async def execute(
        self,
        tool: Tool,
        input_data: dict,
        context: ExecutionContext
    ) -> ToolResult:
        ...
```

调用前必须：

```text
Tool
 ↓
Schema Validation
 ↓
Permission
 ↓
Risk
 ↓
Credential
 ↓
Adapter
 ↓
External System
 ↓
Result Validation
 ↓
Audit
```

---

# 12. Runtime Gateway

```python
class RuntimeAdapter(Protocol):

    async def execute(
        self,
        runtime_config,
        input_data,
        context
    ) -> RuntimeResult:
        ...

    async def stream(...):
        ...

    async def cancel(...):
        ...

    async def health_check(...):
        ...
```

实现：

```text
DifyRuntimeAdapter
CozeRuntimeAdapter
N8nRuntimeAdapter
LangGraphRuntimeAdapter
CustomRuntimeAdapter
```

禁止业务代码直接：

```python
requests.post("https://api.dify...")
```

必须：

```python
runtime_gateway.execute(
    runtime_id,
    payload
)
```

---

# 13. Context Fabric

Context对象：

```typescript
interface ExecutionContext {
  user: UserContext
  organization: OrganizationContext
  permissions: PermissionContext
  conversation?: ConversationContext
  businessObjects: BusinessObjectContext[]
  knowledge: KnowledgeContext[]
  memories: MemoryContext[]
  realtimeEvents: EventContext[]
  task: TaskContext
}
```

Context Builder：

```text
Identity
+
Organization
+
Permission
+
Business Object
+
Knowledge
+
Memory
+
Realtime Event
+
Task
```

---

# 14. Context权限原则

Agent不能因为“检索到了数据”就拥有数据。

所有数据必须经过：

```text
User Permission
AND
Agent Permission
AND
Object Permission
AND
Data Policy
```

最终才进入 Context。

---

# 15. API统一规范

前缀：

```text
/api/v1
```

统一返回：

```json
{
  "success": true,
  "data": {},
  "error": null,
  "request_id": "req_xxx"
}
```

错误：

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "PERMISSION_DENIED",
    "message": "没有访问该客户数据的权限"
  },
  "request_id": "req_xxx"
}
```

---

# 16. Agent API

```http
GET    /agents
POST   /agents
GET    /agents/{id}
PUT    /agents/{id}
DELETE /agents/{id}

GET    /agents/{id}/versions
POST   /agents/{id}/versions

POST   /agents/{id}/test
POST   /agents/{id}/publish
POST   /agents/{id}/pause
```

---

# 17. Task API

```http
GET  /tasks
POST /tasks
GET  /tasks/{id}

POST /tasks/{id}/pause
POST /tasks/{id}/resume
POST /tasks/{id}/cancel
POST /tasks/{id}/retry

GET /tasks/{id}/executions
GET /tasks/{id}/timeline
```

---

# 18. Approval API

```http
GET  /approvals
GET  /approvals/{id}

POST /approvals/{id}/approve
POST /approvals/{id}/reject
POST /approvals/{id}/modify
POST /approvals/{id}/delegate
```

---

# 19. Knowledge API

```http
GET  /knowledge
POST /knowledge
GET  /knowledge/{id}

POST /knowledge/{id}/documents
POST /knowledge/{id}/search
POST /knowledge/{id}/reindex
```

---

# 20. Business Object API

统一：

```http
GET /business-objects
GET /business-objects/{id}
GET /business-objects/{id}/relations
```

类型：

```http
GET /customers
GET /products
GET /orders
GET /suppliers
GET /projects
GET /tickets
```

最终这些接口都应由 Business Object Service 统一抽象。

---

# 21. Integration API

```http
GET  /integrations
POST /integrations
GET  /integrations/{id}
PUT  /integrations/{id}

POST /integrations/{id}/test
POST /integrations/{id}/sync
POST /integrations/{id}/disconnect
```

---

# 22. Event API

```http
GET  /events
POST /events
GET  /events/{id}

GET  /event-subscriptions
POST /event-subscriptions
PUT  /event-subscriptions/{id}
```

Event：

```typescript
interface EnterpriseEvent {
  id: string
  type: string
  source: string
  subjectType?: string
  subjectId?: string
  payload: Record<string, unknown>
  timestamp: string
}
```

---

# 23. 前端页面实现

## Layout

```text
AppLayout
├── Sidebar
├── Topbar
└── PageContainer
```

Sidebar必须支持：

```text
Workspace
AI Copilot
Tasks
Approvals
Agents
Agent Studio
Knowledge
Business
Automation
Integrations
Observability
Governance
```

---

# 24. 工作台页面

必须包含：

```text
Header
 ├── Global Search
 ├── Copilot
 ├── Notification
 └── User

Hero
 └── AI Copilot

Metrics
 ├── AI完成
 ├── 待审批
 ├── 执行中
 └── 节省人工

Work Area
 ├── Running Tasks
 ├── Pending Approvals
 ├── Risks
 └── Recently Completed
```

---

# 25. Copilot页面

必须包含：

```text
ConversationList
Conversation
ExecutionTimeline
ContextPanel
```

执行中必须实时展示：

```text
Agent Router
Planner
Context Retrieval
Knowledge Retrieval
LLM
Skill
Tool
Risk
Approval
Result
```

不要只显示“AI正在思考”。

---

# 26. Agent页面

AgentCard必须显示：

```text
Name
Description
Department
Status
Runtime
Success Rate
Task Count
Skills
Risk Level
```

Agent详情：

```text
Overview
Performance
Skills
Tools
Knowledge
Memory
Permission
Risk
Tasks
Trace
Version
```

---

# 27. Agent Studio

采用：

```text
左：配置导航
中：配置表单
右：Live Test
```

配置：

```text
Basic
Goal
Model
Runtime
Knowledge
Skills
Tools
Memory
Permission
Risk
Approval
Trigger
Test
Publish
```

---

# 28. Task详情

必须是“工作执行控制台”。

顶部：

```text
Task Title
Status
Agent
Risk
Created By
```

中间：

```text
Plan
 ↓
Execution Timeline
```

右侧：

```text
Context
Business Objects
Permissions
Cost
```

底部：

```text
Pause
Resume
Retry
Cancel
Human Takeover
```

---

# 29. Approval详情

必须让用户理解：

```text
为什么要做
AI看到了什么
准备做什么
影响什么
风险是什么
执行成功后会发生什么
```

展示：

```text
Action Summary
Risk
Reason
Evidence
Plan
Impact
Tool Calls
```

操作：

```text
Approve
Reject
Modify
Take Over
```

---

# 30. Observability页面

Trace Tree：

```text
Task
└── Agent Router
    └── Planner
        ├── Context
        ├── Retrieval
        ├── LLM
        ├── Skill
        │   └── Tool
        └── Policy
            └── Approval
```

每个节点显示：

```text
duration
input
output
tokens
cost
status
error
```

---

# 31. Mock数据

至少生成：

## Users

```text
Allen
张敏
王伟
李娜
陈宇
```

## Agents

```text
Sales Agent
Customer Service Agent
SCM Agent
HR Agent
GTM Agent
IPD Agent
Knowledge Agent
Operations Agent
```

## Customers

```text
ACME Corporation
Global Retail Ltd
华东科技
星海集团
```

## Products

```text
X100
X200
ProMax 8
Enterprise Suite
```

## Suppliers

```text
Supplier A
Supplier B
华东供应链
星辰制造
```

## Orders

```text
SO-10291
SO-10292
SO-10293
SO-10294
```

## Tasks

至少20条。

状态覆盖：

```text
RUNNING
WAITING_APPROVAL
COMPLETED
FAILED
PAUSED
```

## Approvals

至少8条。

风险覆盖：

```text
R3
R4
R5
```

---

# 32. Mock业务执行

不要只是静态数据显示。

必须实现一个模拟执行：

```text
用户：
帮我处理 ACME 的500台 X100 询盘。

↓

Router：
Sales Agent

↓

Planner：
1. 查询客户
2. 查询产品
3. 查询库存
4. 查询价格
5. 生成报价
6. 创建CRM记录
7. 发送客户

↓

Tool：
CRM.getCustomer
ERP.getProduct
ERP.getInventory
ERP.getPrice
CRM.createOpportunity

↓

Risk：
发送客户 = R4

↓

Approval：
等待用户批准

↓

用户：
批准

↓

Tool：
CRM.sendMessage

↓

Task：
COMPLETED
```

这条链路必须可以在浏览器中演示。

---

# 33. 前端状态管理

服务端状态：

```text
TanStack Query
```

客户端UI状态：

```text
Zustand
```

不要把所有服务端数据放进 Zustand。

---

# 34. API Client

统一：

```typescript
class ApiClient {

  async get<T>(url: string): Promise<T>

  async post<T>(
    url: string,
    body?: unknown
  ): Promise<T>

  async put<T>(
    url: string,
    body?: unknown
  ): Promise<T>

  async delete<T>(
    url: string
  ): Promise<T>
}
```

每个 domain：

```text
agentApi
taskApi
approvalApi
knowledgeApi
businessApi
integrationApi
observabilityApi
```

---

# 35. WebSocket / SSE

AI执行页面使用：

```text
SSE
```

事件：

```text
task.created
task.started
agent.selected
plan.created
step.started
step.completed
tool.started
tool.completed
risk.detected
approval.required
approval.completed
task.completed
task.failed
```

前端必须能够根据事件更新 Timeline。

---

# 36. Agent Runtime事件协议

统一事件：

```json
{
  "event": "tool.completed",
  "task_id": "task_xxx",
  "execution_id": "exec_xxx",
  "timestamp": "2026-10-30T10:00:00Z",
  "payload": {
    "tool": "ERP.getInventory",
    "duration_ms": 418,
    "status": "success"
  }
}
```

---

# 37. Audit Log原则

任何以下动作必须写 Audit：

```text
登录
创建Agent
修改Agent
发布Agent
修改Tool
修改Policy
修改Permission
读取敏感Business Object
执行Tool
审批
拒绝
修改业务数据
发送外部消息
退款
付款
合同动作
```

Audit不能被普通业务管理员删除。

---

# 38. Security

必须：

- JWT / Session
- RBAC
- ABAC
- API Permission
- Tool Permission
- Data Permission
- Secret不进入日志
- Prompt中的敏感数据脱敏
- Audit Log
- Rate Limit
- Request ID
- Idempotency Key

所有 Credential：

```text
只保存 secret reference
```

禁止明文保存在业务表。

---

# 39. Idempotency

所有写操作：

```http
POST /tasks
POST /approvals/{id}/approve
POST /integrations/{id}/sync
```

支持：

```http
Idempotency-Key
```

避免 Agent Retry 导致：

```text
重复创建订单
重复发送消息
重复退款
重复写CRM
```

---

# 40. Retry

Tool Retry：

```text
网络错误
→ retry

业务拒绝
→ 不retry

权限错误
→ 不retry

参数错误
→ 不retry

5xx
→ retry

timeout
→ retry
```

默认：

```text
max_attempts = 3
backoff = exponential
```

---

# 41. Agent失败处理

Agent不能简单：

```text
try:
  ...
except:
  return error
```

必须区分：

```text
ModelError
ToolError
PermissionError
ApprovalTimeout
BusinessError
ValidationError
IntegrationError
ContextError
TimeoutError
```

错误进入 Task：

```text
FAILED
```

同时允许：

```text
Retry
Resume
Human Takeover
```

---

# 42. 数据库Migration

使用：

```text
Alembic
```

目录：

```text
alembic/
├── versions/
├── env.py
└── script.py.mako
```

禁止手动修改生产数据库。

---

# 43. Seed

提供：

```bash
python -m scripts.seed
```

自动生成：

- 用户
- 组织
- Agent
- Skill
- Tool
- Task
- Approval
- Customer
- Product
- Order
- Supplier
- Integration
- Policy

---

# 44. 本地开发

推荐：

```text
docker compose
```

服务：

```text
web
api
worker
postgres
redis
minio
```

可选：

```text
dify
n8n
langfuse
```

开发时没有真实 ERP / CRM 也可以：

```text
Mock ERP Adapter
Mock CRM Adapter
Mock OA Adapter
```

但是 Adapter Interface 必须与真实企业系统一致。

---

# 45. Docker结构

```yaml
services:

  web:
    build: ./apps/web

  api:
    build: ./apps/api

  worker:
    build: ./apps/api

  postgres:
    image: postgres

  redis:
    image: redis

  minio:
    image: minio
```

---

# 46. 环境变量

统一：

```text
DATABASE_URL
REDIS_URL

JWT_SECRET

OBJECT_STORAGE_ENDPOINT
OBJECT_STORAGE_ACCESS_KEY
OBJECT_STORAGE_SECRET_KEY

LLM_API_KEY

DIFY_BASE_URL
DIFY_API_KEY

COZE_BASE_URL
COZE_API_KEY

N8N_BASE_URL
N8N_API_KEY

LANGFUSE_HOST
LANGFUSE_PUBLIC_KEY
LANGFUSE_SECRET_KEY
```

所有配置通过 Settings / Config Service 读取。

---

# 47. 日志规范

日志必须包含：

```text
timestamp
level
service
request_id
user_id
task_id
execution_id
message
metadata
```

示例：

```json
{
  "level": "INFO",
  "service": "task-engine",
  "request_id": "req_123",
  "task_id": "task_123",
  "execution_id": "exec_123",
  "message": "task completed"
}
```

---

# 48. 可观测性

至少：

```text
Application Metrics
API Metrics
Task Metrics
Agent Metrics
Tool Metrics
LLM Metrics
Queue Metrics
```

核心：

```text
Agent Success Rate
Task Success Rate
Tool Success Rate
Average Latency
P95 Latency
Token Usage
AI Cost
Approval Rate
Human Intervention Rate
```

---

# 49. 最终验收Demo

必须能够完整演示：

## Demo 1：客户询盘

```text
用户输入：
处理ACME 500台X100询盘。

↓

Sales Agent

↓

查询CRM

↓

查询ERP

↓

生成报价

↓

R4

↓

Approval

↓

批准

↓

发送客户

↓

CRM写入

↓

Task完成

↓

Trace记录
```

## Demo 2：供应链风险

```text
ERP事件
↓
Supplier A延期
↓
SCM Agent
↓
查询订单
↓
查询库存
↓
风险判断
↓
创建风险任务
↓
通知采购
```

## Demo 3：知识问答

```text
用户：
X100售后政策是什么？

↓

Knowledge Agent

↓

Hybrid Retrieval

↓

Business Object Context

↓

生成答案

↓

显示来源
```

---

# 50. Cursor执行要求

Cursor收到本文件后：

### 第一阶段：建立工程骨架

不要直接写所有页面。

先建立：

```text
domain
application
infrastructure
adapters
api
web
```

### 第二阶段：建立数据库

完成：

```text
Alembic
Models
Repositories
Seed
```

### 第三阶段：完成核心执行链

优先：

```text
Task
Agent
Skill
Tool
Policy
Approval
Execution
```

### 第四阶段：完成 Runtime Gateway

支持：

```text
MockRuntime
DifyAdapter
N8nAdapter
LangGraphAdapter
CozeAdapter
```

至少 MockRuntime 必须完整可运行。

### 第五阶段：完成前端

按照产品设计实现全部页面。

### 第六阶段：接入SSE

让 Task / Agent Execution 能实时展示。

### 第七阶段：完成Observability

Trace + Audit + Cost。

---

# 51. Cursor开发完成后的判断标准

不是：

> 页面看起来很漂亮。

而是：

> 是否真正形成一个可以执行企业工作的 AI Operating System。

必须回答：

```text
谁发起？
哪个Agent？
为什么选择这个Agent？
使用了什么Context？
调用了什么Skill？
Skill使用什么Tool？
Tool操作哪个系统？
是否有权限？
风险是多少？
是否需要审批？
谁批准？
最终修改了什么？
执行结果是什么？
耗时多少？
花了多少钱？
Trace在哪里？
Audit在哪里？
```

如果任何一项无法回答，则说明执行链仍然不完整。

---

# 52. 最终系统能力图

```text
                         Enterprise AI WorkOS
                                  │
        ┌─────────────────────────┼────────────────────────┐
        │                         │                        │
     AI Workspace             AI Employees             AI Ops
        │                         │                        │
    Copilot/Search          HR/GTM/Sales/SCM         Task/Workflow
        │                     Customer/IPD             Event/Approval
        └─────────────────────────┼────────────────────────┘
                                  │
                           Agent Platform
                                  │
        ┌──────────────┬──────────┼──────────┬──────────────┐
        │              │          │          │              │
      Router         Planner    Skills     Memory        Policy
        │              │          │          │              │
        └──────────────┴──────────┼──────────┴──────────────┘
                                  │
                         Enterprise Context
                                  │
        ┌──────────────┬──────────┼──────────┬──────────────┐
        │              │          │          │              │
     Knowledge      Business    Graph     Identity      Realtime
                    Objects
                                  │
                           Tool Mesh / MCP
                                  │
       ┌──────────────┬───────────┼──────────┬──────────────┐
       │              │           │          │              │
      ERP            CRM          OA        DB             RPA
       │              │           │          │              │
       └──────────────┴───────────┼──────────┴──────────────┘
                                  │
                         Runtime Gateway
                                  │
               Dify / Coze / n8n / LangGraph
                                  │
                            LLM / Models
```

---

# 53. 最终开发原则

**架构完整性优先于实现速度。**

允许：

```text
Mock ERP
Mock CRM
Mock OA
Mock LLM
Mock Runtime
```

不允许：

```text
Mock Agent Model
Mock Task Model
删除Policy
删除Approval
删除Execution
删除Trace
删除Business Object
删除Context
```

因为这些不是“未来功能”，而是 Enterprise AI WorkOS 的核心架构。

---

# 54. 交付物

最终代码仓库必须包含：

```text
README.md
ARCHITECTURE.md
API.md
DATABASE.md
AGENT.md
SECURITY.md
DEPLOYMENT.md

apps/
services/
domain/
adapters/
packages/
infra/
scripts/
tests/
```

并提供：

```bash
docker compose up -d
```

能够启动完整演示环境。

最终打开：

```text
http://localhost:3000
```

即可看到 WorkOS。

---

# 55. 一句话开发目标

> 不要做一个“企业AI聊天工具”，要做一个“AI能够真正调用企业系统、执行任务、等待审批、恢复执行并留下完整审计链路”的企业 AI Work Operating System。
