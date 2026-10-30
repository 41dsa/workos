# Enterprise AI WorkOS
## 企业级 AI Agent 智能提效与业务自动化中台——最终产品设计文档

> 文档用途：作为产品、交互、前端、后端、AI Agent 开发的统一设计基线，并直接交给 Cursor 作为实现依据。
>
> 设计原则：**不采用 V1/V2/V3 产品迭代切割；本文件直接描述最终产品形态。实现时允许使用成熟开源组件、Mock 企业系统和 Adapter，但不得破坏最终架构边界。**

---

# 1. 产品定义

## 1.1 产品名称

**Enterprise AI WorkOS**

中文名称：**企业级 AI Agent 智能提效与业务自动化中台**

一句话定义：

> 连接企业组织、人、知识、数据、业务对象、业务系统与 AI Agent 的智能工作操作系统。

核心理念：

> AI 自动发现任务 → 理解上下文 → 制定计划 → 调用技能和企业系统 → 执行业务动作 → 风险判断 → 必要时请求人工审批 → 持续执行 → 记录结果与审计。

人不再负责重复操作，而主要负责：
- 审核
- 授权
- 修改
- 暂停
- 驳回
- 接管
- 处理异常

---

# 2. 产品边界

WorkOS 不是：
- 企业聊天机器人
- 单纯 Dify 替代品
- 单纯 Coze 替代品
- 单纯工作流平台
- 单纯知识库
- 单纯 ERP/OA

WorkOS 是企业 AI 的**统一控制层与工作执行层**。

底层系统仍然存在：
- ERP：SAP / 金蝶 / 用友
- CRM：Salesforce 等
- OA：钉钉 / 飞书 / 企业微信
- HR / SCM / MES / WMS / 财务系统
- Dify / Coze / n8n / LangGraph
- 各类 LLM / 图像模型

WorkOS 负责统一连接这些系统，并向上提供统一的 Agent、任务、上下文、权限、风险、审批、审计能力。

---

# 3. 产品目标

## 3.1 核心目标

1. 一个入口访问企业 AI 能力
2. 一个 Agent 可以访问跨系统企业上下文
3. 一个任务可以跨多个业务系统执行
4. 一个企业可以统一管理 Agent / Skill / Tool / Workflow
5. 所有高风险 AI 行为可审批、可暂停、可追踪
6. 所有 AI 执行过程可观测、可审计
7. Agent 与业务系统解耦
8. Dify / Coze / n8n / LangGraph 均作为可插拔运行时
9. 企业知识不只是文档，还包括业务对象、实时数据、企业关系和 Agent Memory
10. AI 可以从“回答问题”升级为“完成工作”

---

# 4. 最终产品信息架构

```text
Enterprise AI WorkOS
│
├── 工作台
│   ├── AI Copilot
│   ├── 我的任务
│   ├── 待我审批
│   ├── AI 今日工作
│   ├── 最近执行
│   └── 数据看板
│
├── AI 员工
│   ├── HR Agent
│   ├── GTM Agent
│   ├── Sales Agent
│   ├── Customer Service Agent
│   ├── IPD Agent
│   ├── SCM Agent
│   ├── Operations Agent
│   ├── Knowledge Agent
│   └── Finance Agent
│
├── Agent Studio
│   ├── Agent
│   ├── Skill
│   ├── Tool
│   ├── Workflow
│   ├── Event
│   ├── Runtime
│   └── 发布管理
│
├── 企业知识
│   ├── 知识空间
│   ├── 文档
│   ├── 数据源
│   ├── 企业实体
│   ├── 企业关系图
│   ├── 检索测试
│   └── 知识更新
│
├── 业务中心
│   ├── 客户
│   ├── 产品
│   ├── 订单
│   ├── 供应商
│   ├── 项目
│   ├── 工单
│   ├── 员工
│   ├── 合同
│   ├── 发票
│   └── 物流
│
├── 自动化
│   ├── 工作流
│   ├── 事件
│   ├── 自动任务
│   ├── 定时任务
│   └── 执行记录
│
├── 企业连接
│   ├── ERP
│   ├── CRM
│   ├── OA
│   ├── HR
│   ├── SCM
│   ├── 数据库
│   ├── API
│   ├── Webhook
│   ├── MCP
│   └── RPA
│
└── 管理与治理
    ├── 用户
    ├── 组织
    ├── 角色
    ├── 权限
    ├── AI Policy
    ├── Risk Policy
    ├── Approval Policy
    ├── 模型
    ├── Runtime
    ├── 监控
    ├── Trace
    ├── 审计日志
    └── 成本
```

---

# 5. 一级页面与路由

前端统一采用 `/app/*`。

| 页面 | 路由 | 核心目的 |
|---|---|---|
| 工作台 | `/app/workspace` | AI 工作入口 |
| AI Copilot | `/app/copilot` | 自然语言执行企业任务 |
| 我的任务 | `/app/tasks` | 查看 AI 工作 |
| 审批中心 | `/app/approvals` | 人工审批 |
| AI 员工 | `/app/agents` | 管理数字员工 |
| Agent详情 | `/app/agents/:id` | 查看 Agent |
| Agent Studio | `/app/studio/agents/:id` | 配置 Agent |
| Skills | `/app/studio/skills` | 技能管理 |
| Tools | `/app/studio/tools` | 工具管理 |
| Workflows | `/app/automation/workflows` | 工作流 |
| Events | `/app/automation/events` | 事件自动化 |
| 知识库 | `/app/knowledge` | 企业知识 |
| 知识详情 | `/app/knowledge/:id` | 知识空间 |
| 业务对象 | `/app/business` | 企业业务数据 |
| 客户 | `/app/business/customers` | 客户 |
| 订单 | `/app/business/orders` | 订单 |
| 项目 | `/app/business/projects` | 项目 |
| 企业连接 | `/app/integrations` | 系统集成 |
| 运行时 | `/app/runtimes` | Dify/Coze/n8n/LangGraph |
| 监控 | `/app/observability` | Trace/指标 |
| 治理 | `/app/governance` | 权限、风险、策略 |
| 系统设置 | `/app/settings` | 企业设置 |

---

# 6. 首页 / 工作台

## 6.1 页面结构

顶部：
- 企业名称
- 全局搜索
- AI Copilot 输入框
- 通知
- 当前用户

左侧：
- 工作台
- AI 员工
- Agent Studio
- 企业知识
- 业务中心
- 自动化
- 企业连接
- 管理与治理

主区域：
1. 今日 AI 工作摘要
2. 待审批任务
3. 正在执行
4. AI 发现的风险
5. 最近完成
6. 业务指标

## 6.2 今日 AI 工作

示例：

```text
AI 今日工作

已自动完成        28
待人工审批         4
执行中             6
异常                2

今日节省人工时间：18.6 小时
```

## 6.3 待审批卡片

显示：
- 任务名称
- Agent
- 发起人
- 风险等级
- AI 建议动作
- 影响对象
- 预计影响
- 审批按钮
- 查看执行计划

按钮：
- 批准
- 拒绝
- 修改后执行
- 暂停
- 转交

---

# 7. AI Copilot

## 7.1 定位

Copilot 是企业统一自然语言入口。

示例：

> “帮我找出最近 7 天客户投诉最多的 10 个产品，并分析主要原因。”

系统执行：

```text
用户请求
 ↓
Agent Router
 ↓
选择 Customer Service Agent
 ↓
Planner
 ↓
查询订单 / 产品 / 工单 / 客诉
 ↓
Knowledge Retrieval
 ↓
分析
 ↓
生成报告
```

如果用户说：

> “把分析报告发给销售负责人。”

系统判断这是外部/内部发送行为，根据 Policy 决定是否需要审批。

## 7.2 Copilot UI

左侧：
- 会话列表

中间：
- 对话
- Agent 执行过程
- Plan
- Tool Calls
- 结果

右侧：
- Context
- 关联客户
- 关联订单
- 关联知识
- 当前 Agent
- 权限
- 风险

---

# 8. AI 员工

AI 员工不是聊天机器人，而是长期存在的企业数字员工。

每个 Agent 必须定义：

```text
Agent
├── Identity
├── Goal
├── Role
├── Model
├── Runtime
├── Knowledge
├── Skills
├── Tools
├── Memory
├── Permissions
├── Policy
├── Approval Rules
├── Trigger
└── Observability
```

## 8.1 Agent列表

每张卡显示：
- Agent名称
- 部门
- 状态
- Runtime
- 最近任务
- 成功率
- 平均耗时
- 成本
- 风险级别

## 8.2 示例 Agent

### HR 招聘 Agent

能力：
- 简历解析
- 候选人匹配
- 面试安排
- 候选人沟通
- 招聘数据分析

### GTM Agent

能力：
- 市场分析
- 竞品分析
- 内容生成
- Campaign 策划
- 线索分析

### Sales Agent

能力：
- 客户画像
- 询盘分析
- 报价辅助
- CRM 更新
- 跟进提醒

### Customer Service Agent

能力：
- 客诉分类
- 产品问答
- 售后处理
- 工单创建
- 退款申请

### IPD Agent

能力：
- 项目风险识别
- 里程碑跟踪
- 项目日报
- 资源冲突分析
- 项目会议总结

### SCM Agent

能力：
- 供应商风险
- 交付延期预测
- 库存风险
- 采购建议
- 物流异常

---

# 9. Agent Studio

## 9.1 Agent配置页面

采用左侧步骤导航 + 中间配置 + 右侧实时测试。

步骤：

```text
基本信息
↓
目标与职责
↓
模型与Runtime
↓
知识
↓
Skills
↓
Tools
↓
Memory
↓
权限
↓
风险策略
↓
触发器
↓
测试
↓
发布
```

## 9.2 Agent配置字段

```typescript
interface Agent {
  id: string
  name: string
  description: string
  departmentId?: string
  goal: string
  role: string
  modelId: string
  runtimeId: string
  knowledgeBaseIds: string[]
  skillIds: string[]
  toolIds: string[]
  memoryPolicyId?: string
  permissionPolicyId: string
  riskPolicyId: string
  approvalPolicyId?: string
  triggerIds: string[]
  status: "draft" | "published" | "paused"
  version: number
}
```

---

# 10. Skill Engine

Skill 是比 Tool 更高一级的能力抽象。

例：

```text
“客户询盘处理”
Skill
 ├── 查询客户
 ├── 查询产品
 ├── 查询库存
 ├── 查询价格
 ├── 生成报价
 └── 更新CRM
```

Agent 不应该直接绑定大量底层 API，而应该优先调用 Skill。

Skill结构：

```typescript
interface Skill {
  id: string
  name: string
  description: string
  inputSchema: JSONSchema
  outputSchema: JSONSchema
  toolIds: string[]
  permissionPolicyId: string
  riskLevel: "R0" | "R1" | "R2" | "R3" | "R4" | "R5"
  version: number
}
```

---

# 11. Tool Registry

统一管理：
- MCP Tool
- REST API
- GraphQL
- Webhook
- Database
- RPA
- Dify App
- Coze Bot
- n8n Workflow
- 自定义 Python Tool

Tool必须有：

```typescript
interface Tool {
  id: string
  name: string
  description: string
  type: "mcp" | "api" | "webhook" | "database" | "rpa" | "dify" | "coze" | "n8n" | "custom"
  inputSchema: JSONSchema
  outputSchema: JSONSchema
  endpoint?: string
  credentialId?: string
  permissionPolicyId: string
  riskLevel: RiskLevel
  timeout: number
  retryPolicy: RetryPolicy
  version: number
  enabled: boolean
}
```

---

# 12. Runtime Gateway

WorkOS 不直接绑定某个 Agent Runtime。

统一接口：

```typescript
interface AgentRuntime {
  id: string
  provider: "dify" | "coze" | "n8n" | "langgraph" | "custom"
  endpoint: string
  authConfig: Credential
  capabilities: string[]
}
```

统一调用：

```text
WorkOS
 ↓
Runtime Gateway
 ↓
Provider Adapter
 ├── Dify Adapter
 ├── Coze Adapter
 ├── n8n Adapter
 ├── LangGraph Adapter
 └── Custom Adapter
```

Adapter必须隐藏供应商差异。

---

# 13. Agent Router

输入：
- 用户请求
- 用户身份
- 组织
- 权限
- 当前上下文
- 可用Agent

输出：
- Agent
- 置信度
- 路由原因
- 是否需要澄清

例如：

```json
{
  "agentId": "customer-service-agent",
  "confidence": 0.94,
  "reason": "请求涉及客户投诉与售后处理"
}
```

---

# 14. Planner

Planner负责把目标拆解为可执行步骤。

示例：

```text
目标：
“分析华东区域客户最近一个月投诉并生成改善建议”

Plan:
1. 查询华东客户
2. 查询投诉工单
3. 关联产品
4. 聚合投诉原因
5. 查询产品知识
6. 分析高频问题
7. 生成改善建议
8. 输出报告
```

Plan节点必须记录：
- nodeId
- name
- type
- dependencies
- status
- input
- output
- executionId

---

# 15. Task Engine

Task 是 WorkOS 的核心业务实体。

状态：

```text
CREATED
 ↓
QUEUED
 ↓
RUNNING
 ↓
WAITING_APPROVAL
 ↓
RUNNING
 ↓
COMPLETED

异常：
FAILED
RETRYING
PAUSED
CANCELLED
```

Task必须支持：
- 异步执行
- 长任务
- 暂停
- 恢复
- 重试
- 人工接管
- 超时
- 失败补偿
- 审批等待

---

# 16. Workflow Engine

原则：

> Workflow解决确定性，Agent解决不确定性。

Workflow适合：
- ERP同步
- 数据清洗
- 审批流程
- 通知
- 定时任务
- 系统间数据同步

Agent适合：
- 分析
- 判断
- 规划
- 内容生成
- 多轮推理

最终形成：

```text
Agentic Workflow
= Agent + Workflow + Tool + Policy + Human
```

---

# 17. Event Engine

实现主动式 AI。

事件来源：
- ERP订单创建
- CRM客户新增
- 物流延期
- 库存低于阈值
- 新投诉
- 新合同
- 项目延期
- 供应商异常

执行：

```text
Event
 ↓
Event Rule
 ↓
Agent Router
 ↓
Agent
 ↓
Plan
 ↓
Risk Check
 ↓
Action
```

示例：

> 供应商连续三天未交货

自动：
1. 识别供应商
2. 查询历史交付
3. 查询当前订单
4. 计算风险
5. 生成风险报告
6. 通知采购负责人
7. 高风险时创建审批任务

---

# 18. Human-in-the-loop

AI不是无条件自动执行。

风险等级：

| 等级 | 行为 | 默认策略 |
|---|---|---|
| R0 | 公共知识读取 | 自动 |
| R1 | 内部信息查询 | 自动 |
| R2 | 内容生成 | 自动 |
| R3 | 修改业务数据 | 权限控制 |
| R4 | 对外发送 | 人工审批 |
| R5 | 财务/合同/付款/核心数据 | 强制审批 |

审批任务必须展示：
- AI为什么做
- AI看到了什么
- AI计划做什么
- 将影响什么
- 风险等级
- 工具调用
- 预期结果

---

# 19. 企业 Context Fabric

这是平台核心能力之一。

Context由以下内容组成：

```text
Identity
Organization
Permission
Knowledge
Business Objects
Enterprise Graph
Memory
Real-time Context
Conversation
Task Context
```

示例：

用户问：

> “这个客户为什么最近不下单？”

系统不只是搜索知识库，而是组合：

```text
Customer
+
Order History
+
Product
+
Sales Activity
+
Complaint
+
Contract
+
Conversation
+
Knowledge
```

然后交给 Agent。

---

# 20. 企业知识体系

企业知识不等于 PDF 向量库。

知识来源：

```text
Documents
Structured Data
Business Objects
Database
ERP
CRM
OA
Enterprise Graph
Agent Memory
Real-time Events
```

检索能力：

- Keyword Search
- Semantic Search
- Hybrid Search
- RAG
- Graph RAG
- Agentic Retrieval
- Business Object Retrieval

推荐底层参考 RAGFlow 的企业 RAG/Context 思路；WorkOS 自身负责统一知识权限、业务上下文和 Agent 使用方式。

---

# 21. Business Object

统一企业业务对象：

```text
Employee
Customer
Product
Order
Supplier
Project
Contract
Ticket
Opportunity
Campaign
Invoice
Shipment
```

每个对象包含：
- id
- type
- sourceSystem
- sourceId
- attributes
- owner
- organization
- permissions
- relations
- updatedAt

---

# 22. Enterprise Graph

示例：

```text
员工
 └── 属于 → 销售部
       └── 负责 → 客户
              └── 购买 → 产品
                     └── 对应 → 订单
                            └── 来自 → 供应商
```

Graph用于：
- 关系发现
- 权限过滤
- 上下文增强
- Agent推理
- 风险分析

---

# 23. 企业连接中心

连接器分类：

### OA
- 钉钉
- 飞书
- 企业微信

### ERP
- SAP
- 金蝶
- 用友

### CRM
- Salesforce
- 企业CRM

### SCM
- WMS
- MES
- SRM

### 数据
- PostgreSQL
- MySQL
- SQL Server
- REST API
- Webhook

### AI Runtime
- Dify
- Coze
- n8n
- LangGraph

### Tool Protocol
- MCP

每个连接器需要：
- 连接状态
- Credential
- 权限范围
- 数据同步状态
- 最近同步时间
- 错误日志
- 测试连接

---

# 24. Governance

治理中心包含：

```text
Identity
RBAC
ABAC
Agent Policy
Model Policy
Tool Policy
Data Policy
Risk Policy
Approval Policy
Audit
Cost
Security
Compliance
```

---

# 25. 权限模型

采用：

```text
RBAC + ABAC + Data Permission
```

RBAC：
- Admin
- Manager
- Employee
- Auditor
- AI Operator

ABAC属性：
- department
- position
- region
- project
- customer
- dataLevel

权限判断：

```text
Can User
AND
Can Agent
AND
Can Tool
AND
Can Business Object
AND
Risk Policy Pass
```

---

# 26. AI Governance

每次执行必须生成：

```text
Execution
 ├── user
 ├── agent
 ├── task
 ├── model
 ├── prompt
 ├── context
 ├── retrieval
 ├── plan
 ├── toolCalls
 ├── approval
 ├── action
 ├── result
 ├── tokenUsage
 ├── latency
 └── cost
```

---

# 27. Observability

建议使用 Langfuse / OpenTelemetry 等成熟方案承接 AI Trace，再由 WorkOS 做统一业务层展示。

Trace页面需要展示：

```text
Task
 ↓
Agent Router
 ↓
Planner
 ↓
Knowledge Retrieval
 ↓
LLM
 ↓
Tool Call
 ↓
Risk Check
 ↓
Approval
 ↓
Business Action
```

每个节点：
- 开始时间
- 结束时间
- duration
- input
- output
- token
- cost
- error

---

# 28. 数据模型

核心实体：

```text
User
Organization
Role
Permission

Agent
AgentVersion
AgentRuntime

Skill
SkillVersion

Tool
ToolVersion

Task
TaskExecution

Workflow
WorkflowExecution

Event
EventSubscription

Knowledge
Document
KnowledgeChunk
KnowledgeEntity

BusinessObject
Customer
Product
Order
Supplier
Project
Contract
Ticket
Employee

Memory
Conversation
Context

Approval
Policy
RiskRule

Integration
Connector
Credential

Execution
Trace
AuditLog
```

---

# 29. 核心API设计

统一前缀：

`/api/v1`

### Agent

```http
GET /agents
POST /agents
GET /agents/{id}
PUT /agents/{id}
POST /agents/{id}/publish
POST /agents/{id}/pause
POST /agents/{id}/test
```

### Task

```http
GET /tasks
POST /tasks
GET /tasks/{id}
POST /tasks/{id}/pause
POST /tasks/{id}/resume
POST /tasks/{id}/cancel
POST /tasks/{id}/retry
```

### Approval

```http
GET /approvals
GET /approvals/{id}
POST /approvals/{id}/approve
POST /approvals/{id}/reject
POST /approvals/{id}/modify
```

### Tool

```http
GET /tools
POST /tools
PUT /tools/{id}
POST /tools/{id}/test
```

### Knowledge

```http
GET /knowledge
POST /knowledge
POST /knowledge/{id}/documents
POST /knowledge/{id}/search
```

### Integration

```http
GET /integrations
POST /integrations
POST /integrations/{id}/test
POST /integrations/{id}/sync
```

---

# 30. 推荐工程目录

```text
enterprise-ai-workos/
├── apps/
│   ├── web/
│   └── api/
├── services/
│   ├── agent-router/
│   ├── task-engine/
│   ├── workflow-engine/
│   ├── event-engine/
│   ├── context-service/
│   ├── knowledge-service/
│   ├── policy-service/
│   ├── approval-service/
│   ├── integration-service/
│   ├── runtime-gateway/
│   └── observability-service/
├── packages/
│   ├── domain/
│   ├── schemas/
│   ├── sdk/
│   └── ui/
├── adapters/
│   ├── dify/
│   ├── coze/
│   ├── n8n/
│   ├── langgraph/
│   ├── mcp/
│   ├── erp/
│   ├── crm/
│   └── oa/
├── infra/
│   ├── docker/
│   ├── postgres/
│   ├── redis/
│   └── observability/
└── docs/
```

实现时可以先采用模块化单体部署，但代码边界必须保持上述服务边界；未来可以独立拆分，不允许业务逻辑互相直接耦合。

---

# 31. 推荐技术实现

前端：
- Next.js
- TypeScript
- Tailwind CSS
- shadcn/ui
- React Query
- Zustand

后端：
- FastAPI
- Python
- Pydantic
- SQLAlchemy
- PostgreSQL
- Redis

异步：
- Celery / Redis 或 RabbitMQ
- 长任务可采用 Temporal

AI：
- Dify
- Coze
- n8n
- LangGraph
- MCP

知识：
- PostgreSQL + pgvector
- Elasticsearch/OpenSearch
- RAGFlow（可作为独立知识引擎）

观测：
- OpenTelemetry
- Langfuse

部署：
- Docker Compose
- Nginx
- HTTPS
- PostgreSQL
- Redis
- 对象存储

---

# 32. 前端组件规范

必须建立：

```text
components/
├── layout/
├── navigation/
├── agent/
├── task/
├── approval/
├── workflow/
├── knowledge/
├── business/
├── integration/
├── governance/
├── observability/
└── common/
```

关键通用组件：

- StatusBadge
- RiskBadge
- AgentCard
- TaskCard
- ApprovalCard
- ToolCallTimeline
- ExecutionTimeline
- AgentPlan
- ContextPanel
- BusinessObjectCard
- KnowledgeSourceList
- TraceTree
- PermissionMatrix
- PolicyEditor
- IntegrationCard
- MetricCard

---

# 33. 交互原则

## 33.1 AI执行过程必须可见

不要只显示：

> “正在思考……”

应显示：

```text
正在分析请求
✓ 已选择 Customer Service Agent
✓ 已读取客户信息
✓ 已查询订单
✓ 已检索知识
→ 正在生成处理方案
⚠ 需要审批：退款金额 ¥8,500
```

## 33.2 用户可以随时接管

执行中提供：
- 暂停
- 修改计划
- 跳过步骤
- 重试
- 取消
- 人工接管

## 33.3 风险动作必须突出

R4/R5 使用明显风险标识，但不要依赖颜色单独表达状态，同时显示文字。

---

# 34. HTML 原型要求

原型必须至少实现：

1. 左侧导航切换
2. 工作台
3. AI Copilot
4. Agent列表
5. Agent详情
6. 任务中心
7. 审批中心
8. 知识库
9. 企业连接
10. 自动化
11. 治理
12. 监控
13. Agent执行详情抽屉
14. 审批弹窗
15. Copilot模拟执行
16. 搜索
17. 筛选
18. 状态切换
19. 模态框
20. Toast
21. 响应式布局

原型数据使用本地 Mock，不依赖后端。

---

# 35. Cursor实现约束

把本文件交给 Cursor 后，Cursor 必须遵循：

1. 不删除任何一级模块
2. 不把系统实现成聊天页面
3. 不把 Agent、Workflow、Skill、Tool 混成一个概念
4. 不直接把 Dify 当成整个产品
5. 所有企业系统通过 Integration / Adapter 接入
6. 所有 AI 执行必须有 Task / Execution
7. 高风险动作必须经过 Policy
8. 需要审批的动作进入 Approval
9. Agent必须拥有权限、Skill、Tool、Knowledge、Runtime等明确绑定
10. 所有执行必须可追踪
11. 页面状态必须能够表达 Draft / Running / Waiting Approval / Completed / Failed / Paused
12. 使用 TypeScript 类型约束前端数据
13. 后端 API 必须与领域模型保持一致
14. Mock 数据必须模拟真实企业场景
15. 原型中的交互逻辑不得被删除
16. UI设计采用企业SaaS风格，而非营销官网
17. 保持模块边界，禁止在页面组件中直接写复杂业务逻辑

---

# 36. 关键业务演示场景

## 场景A：客户询盘自动处理

输入：

> “客户 ACME 询问 500 台 X100 产品价格、交期和售后政策。”

Agent执行：

```text
识别客户
→ 查询CRM
→ 查询产品
→ 查询库存
→ 查询价格
→ 查询售后知识
→ 生成报价
→ 风险检查
→ 创建CRM跟进记录
→ 输出客户回复
```

如果直接向客户发送邮件/消息：

```text
R4
→ Approval
→ 人工批准
→ 发送
```

## 场景B：供应链风险

事件：

```text
Supplier A
连续3天延期
```

系统：

```text
Event
→ SCM Agent
→ 查询供应商历史
→ 查询订单
→ 查询库存
→ 预测缺货
→ 生成风险等级
→ 通知采购
→ 创建风险任务
```

## 场景C：招聘

```text
新简历进入招聘系统
→ HR Agent
→ 解析简历
→ 匹配职位
→ 查询岗位要求
→ 评分
→ 生成面试建议
→ 创建面试任务
```

---

# 37. 产品成功指标

不只看聊天量。

核心指标：

### AI执行率
`自动完成任务数 / AI发起任务数`

### 人工介入率
`人工介入任务 / 总任务`

### 自动化成功率
`成功完成任务 / 总执行任务`

### 平均人工节省时间
`AI任务预计人工时间 - 实际人工介入时间`

### Tool成功率
`成功Tool Call / 总Tool Call`

### Agent成功率
`成功Agent Task / 总Agent Task`

### 审批通过率
`批准任务 / 总审批任务`

### AI成本
`模型Token成本 + Runtime成本 + Tool成本`

---

# 38. 开源项目与成熟产品参考

设计参考方向：

- Dify：Agentic Workflow、RAG、模型管理、Agent工具体系。citeturn0search3turn0search8
- n8n：企业自动化、AI工作流、连接器生态、Human Approval。citeturn0search9
- LangGraph：长任务、状态化 Agent、持久化、Human-in-the-loop。citeturn0search2turn0search5
- RAGFlow：企业RAG、Agentic RAG、Context Engine。citeturn0search0turn0search15
- Langfuse：LLM/Agent Trace、成本、延迟、调试和评估。citeturn0search10turn0search13
- MCP：统一AI与工具/资源连接协议，应作为企业Tool Mesh的重要接入方式。
- Salesforce Agentforce：企业Agent与CRM业务对象结合的产品思路。
- ServiceNow：AI Agent与企业工作流结合的产品思路。
- Microsoft Copilot Studio：企业级Agent构建、连接器与治理思路。
- SAP Joule：企业业务系统与AI助手/Agent融合思路。
- UiPath：企业自动化、RPA、人机协同思路。
- Glean：企业搜索、知识与工作助手思路。
- Palantir AIP：企业数据、Agent、权限与业务行动闭环思路。

WorkOS不复制这些产品，而是抽取其成熟能力，并形成统一的跨系统AI控制层。

---

# 39. 最终产品核心竞争力

真正的壁垒不是：

> “我有多少个Agent。”

而是：

```text
Enterprise Context
+
Agent Runtime
+
Skill / Tool Mesh
+
Business Objects
+
Workflow / Event
+
Permission
+
Risk
+
Human Approval
+
Observability
+
Cross-System Execution
```

最终目标：

> **让企业拥有一个可以真正“干活”的 AI 工作操作系统。**

---

# 40. Cursor开发顺序

虽然产品不采用V1/V2迭代，但代码实现建议按照依赖关系建设：

```text
Domain Model
↓
Auth / Organization / Permission
↓
Task / Execution
↓
Agent / Skill / Tool
↓
Runtime Gateway
↓
Context / Knowledge
↓
Policy / Risk / Approval
↓
Workflow / Event
↓
Integration
↓
Observability
↓
Business Agents
↓
Frontend全页面
```

这只是**工程依赖顺序**，不是产品版本规划。

---

# 41. 最终验收标准

系统完成后，至少能够完整演示：

```text
用户自然语言请求
↓
Agent Router
↓
Agent
↓
Planner
↓
Context
↓
Skill
↓
Tool
↓
Risk Policy
↓
Human Approval
↓
Enterprise System
↓
Task Result
↓
Memory
↓
Audit / Trace
```

并且能够从 UI 上查看完整执行链路。

**如果一个业务动作无法做到“谁发起、哪个Agent、用了什么上下文、调用了什么工具、为什么执行、是否审批、执行结果是什么、花了多少成本、最终修改了什么”，则该动作不能视为企业级 AI 自动化能力。**
