# Enterprise AI WorkOS - Cursor Quick Index

## 必读文件
- Enterprise_AI_WorkOS_产品设计文档.md：产品与交互基线
- Enterprise_AI_WorkOS_Cursor开发总规范.md：工程实现基线

## 核心执行链
User → Agent Router → Agent → Planner → Context → Skill → Tool → Policy → Approval → Enterprise System → Result → Trace/Audit

## 核心领域
Identity / Organization / Agent / Skill / Tool / Task / Workflow / Event / Knowledge / Business Object / Approval / Policy / Integration / Observability

## 首批必须可运行的业务Demo
1. ACME 500台 X100 客户询盘
2. Supplier A 供应链延期风险
3. X100 售后政策知识问答

## 必须保留的最终架构
- Agent Router
- Planner
- Skill Engine
- Tool Registry
- Task Engine
- Workflow Engine
- Event Engine
- Context Fabric
- Knowledge Fabric
- Business Object
- Enterprise Graph
- Runtime Gateway
- Policy/Risk
- Human-in-the-loop
- Observability
- Audit

## 禁止
- 把系统做成聊天机器人
- 直接耦合Dify
- 页面直连第三方系统
- 删除Task/Execution/Policy/Approval/Trace
- 用V1/V2/V3切产品架构
