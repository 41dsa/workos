# Architecture

Enterprise AI WorkOS 是企业 AI 工作操作系统：Agent 在 Policy / Approval 约束下，经 Skill → Tool → Adapter 操作企业系统，并留下 Trace / Audit。

## 分层

```text
apps/web          UI（Workspace / Copilot / Demos / Tasks / Approvals …）
apps/api          FastAPI 入口、鉴权、统一响应信封
services/         Application Services（Task/Policy/Approval/Demo/…）
domain/           领域实体与枚举（不依赖具体框架细节）
adapters/         Runtime / ERP / CRM / OA / Queue
infrastructure/   DB Models / Repositories / Config / Security
```

请求路径：

```text
API → Application Service → Domain → Infrastructure / Adapter
```

AI 执行路径：

```text
Agent → Planner → Context Fabric → Skill → Tool → Policy → Approval? → Adapter → Enterprise System
                                                                         ↓
                                                              Trace / Audit / Memory
```

## 核心服务

| 服务 | 职责 |
| --- | --- |
| TaskEngine | 任务状态机、执行计划推进、ToolCall 记录 |
| Planner | 按 Agent 生成确定性 Plan（询盘 / SCM / Knowledge） |
| PolicyService | R0–R5 风险与审批门禁 |
| ApprovalService | 批准 / 拒绝 / 修改 / 转交，批准后恢复任务 |
| RuntimeGateway | Mock / Dify / Coze / n8n / LangGraph 统一入口 |
| ContextService | User∩Agent∩Data 权限过滤后的执行上下文 |
| KnowledgeService | 文档切分、确定性 embedding、hybrid search |
| BusinessObjectService | 统一业务对象读写与 relations |
| IntegrationService | 连接企业系统并 sync → BO |
| WorkflowEngine / EventEngine | 事件订阅 → 工作流 → Agent Task / OA 通知 |
| ObservabilityService / AuditService | Trace 树、指标、不可删审计 |
| DemoService | AGENTS.md 三条端到端演示编排 |

## Runtime / Tool Mesh

- Runtime：**禁止**业务代码直接 `requests.post` 到 Dify 等；统一 `RuntimeGateway.execute`。
- Enterprise Tool：经 `adapters/enterprise/tool_mesh.py` 路由到 Mock ERP / CRM / OA。
- 有 Session 时读路径可叠加 Business Object；写路径（如 `CRM.createOpportunity`）回写 BO。

## 风险与审批

```text
R0–R2 自动执行
R3 权限检查
R4 对外发送 → 默认人工审批
R5 财务/合同/付款 → 强制审批
```

询盘 Demo 在 `CRM.sendMessage`（R4）停在 `WAITING_APPROVAL`，批准后继续至 `COMPLETED`。

## 前端

Next.js App Router；服务端状态 TanStack Query，UI 状态 Zustand。任务执行页通过 SSE `/tasks/{id}/events` 刷新 Timeline。
