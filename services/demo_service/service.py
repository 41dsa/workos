"""Orchestrate AGENTS.md Demo 1/2/3 end-to-end runs."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError
from domain.identity.entities import User
from infrastructure.db.models.agent import AgentModel
from domain.agent.catalog import is_demo_listed
from services.approval_service.service import ApprovalService
from services.context_service.service import ContextService
from services.event_engine.service import EventEngine
from services.observability_service.service import ObservabilityService
from services.task_engine.engine import TaskEngine
from services.workflow_engine.service import WorkflowEngine

DEMO_CATALOG: list[dict[str, Any]] = [
    {
        "code": "cs-complaint",
        "name": "Demo：客服物流投诉",
        "description": "客服 Agent → 查客户/订单/物流 → 建工单 → 起草回复 → R4 审批 → 回复客户",
        "agent_code": "customer-service-agent",
        "systems": ["cs-customers", "cs-orders", "cs-logistics", "cs-tickets"],
        "prompt": "帮我处理 CUS10001 订单 SO20261030001 物流滞留投诉",
    },
    {
        "code": "inquiry",
        "name": "Demo 1：客户询盘",
        "description": "销售 Agent → 查 CRM/ERP → 生成报价 → R4 审批 → 发送客户 → 留下 Trace",
        "agent_code": "sales-agent",
        "systems": ["mock-crm", "mock-erp"],
        "prompt": "处理 ACME 500台 X100 询盘",
    },
    {
        "code": "supplier-risk",
        "name": "Demo 2：供应链风险",
        "description": "ERP 延期事件 → 工作流 → 供应链 Agent → OA 通知采购",
        "agent_code": "scm-agent",
        "systems": ["mock-erp", "mock-oa"],
        "prompt": "Supplier A 延期，评估供应链风险",
    },
    {
        "code": "knowledge-qa",
        "name": "Demo 3：知识问答",
        "description": "知识 Agent → 混合检索 → 业务对象上下文 → 带来源回答",
        "agent_code": "knowledge-agent",
        "systems": ["knowledge", "business-object"],
        "prompt": "X100 售后政策是什么？",
    },
    {
        "code": "ops-analytics",
        "name": "Demo 4：运营数据分析",
        "description": "数据分析 Agent → 统计订单/销售/工单/物流 → 生成结论与建议（R1/R2，无审批）",
        "agent_code": "data-agent",
        "systems": ["cs-orders", "cs-tickets", "cs-logistics"],
        "prompt": "统计本周订单量、销售额和物流滞留情况",
    },
    {
        "code": "competitor-research",
        "name": "Demo 5：竞品市场研究",
        "description": "研究 Agent → web_search 真实检索 → 整理带来源的研究报告（R1/R2，无审批）",
        "agent_code": "research-agent",
        "systems": ["web-search"],
        "prompt": "智能电热水壶竞品市场要点与对比",
    },
    {
        "code": "content-draft",
        "name": "Demo 6：内容运营成稿",
        "description": "内容 Agent → 生成草稿入库 → 润色 → R4 审批发布",
        "agent_code": "content-agent",
        "systems": ["content-drafts"],
        "prompt": "写一篇 X100 智能电热水壶公众号种草文案",
    },
    {
        "code": "meeting-minutes",
        "name": "Demo 7：会议纪要",
        "description": "会议 Agent → 纪要入库 → 提取行动项（R1/R2 自动）",
        "agent_code": "meeting-agent",
        "systems": ["meeting-records"],
        "prompt": "周会：确认 Q4 促销方案，待办-张敏负责物料，跟进-王伟对接渠道，DDL 周五",
    },
]


class DemoService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._tasks = TaskEngine(session)
        self._approvals = ApprovalService(session)
        self._events = EventEngine(session)
        self._observability = ObservabilityService(session)

    def list_demos(self, *, include_hidden: bool = False) -> list[dict[str, Any]]:
        if include_hidden:
            return list(DEMO_CATALOG)
        return [item for item in DEMO_CATALOG if is_demo_listed(str(item["code"]))]

    def get_demo(self, code: str) -> dict[str, Any]:
        for item in DEMO_CATALOG:
            if item["code"] == code:
                return item
        raise NotFoundError(f"Demo 不存在: {code}")

    def run_demo(
        self,
        code: str,
        *,
        user: User,
        auto_approve: bool = False,
    ) -> dict[str, Any]:
        demo = self.get_demo(code)
        if code == "cs-complaint":
            return self._run_cs_complaint(demo, user=user, auto_approve=auto_approve)
        if code == "inquiry":
            return self._run_inquiry(demo, user=user, auto_approve=auto_approve)
        if code == "supplier-risk":
            return self._run_supplier_risk(demo, user=user)
        if code == "knowledge-qa":
            return self._run_knowledge_qa(demo, user=user)
        if code == "ops-analytics":
            return self._run_ops_analytics(demo, user=user)
        if code == "competitor-research":
            return self._run_competitor_research(demo, user=user)
        if code == "content-draft":
            return self._run_content_draft(demo, user=user, auto_approve=auto_approve)
        if code == "meeting-minutes":
            return self._run_meeting_minutes(demo, user=user)
        raise ValidationFailedError(f"不支持的 Demo: {code}")

    def _agent_by_code(self, code: str) -> AgentModel:
        agent = self._session.scalar(select(AgentModel).where(AgentModel.code == code))
        if agent is None:
            raise NotFoundError(f"Agent 不存在: {code}")
        return agent

    def _run_cs_complaint(
        self,
        demo: dict[str, Any],
        *,
        user: User,
        auto_approve: bool,
    ) -> dict[str, Any]:
        agent = self._agent_by_code("customer-service-agent")
        task = self._tasks.create_task(
            title=demo["prompt"],
            user_id=user.id,
            agent_id=agent.id,
            description="Stage18 Demo 客服物流投诉",
            risk_level="R4",
            input_data={
                "query": demo["prompt"],
                "customer_no": "CUS10001",
                "order_no": "SO20261030001",
                "tracking_no": "SF123456789",
                "subject": "物流滞留投诉",
                "description": "包裹在杭州转运中心滞留，请尽快处理",
                "demo": "cs-complaint",
            },
            auto_start=True,
        )
        approval_id = None
        if task.status == "WAITING_APPROVAL" and auto_approve:
            pending = [
                item
                for item in self._approvals.list_approvals(status="pending")
                if item.task_id == task.id
            ]
            if pending:
                approval = self._approvals.approve(
                    pending[0].id,
                    approver_id=user.id,
                    comment="Demo 自动批准回复客户",
                )
                approval_id = str(approval.id)
                task = self._tasks.get_task(task.id)
        elif task.status == "WAITING_APPROVAL":
            pending = [
                item
                for item in self._approvals.list_approvals(status="pending")
                if item.task_id == task.id
            ]
            if pending:
                approval_id = str(pending[0].id)

        timeline = self._tasks.timeline(task.id)
        tool_codes = [
            event.get("tool_code")
            for event in timeline
            if event.get("kind") == "tool_call" and event.get("tool_code")
        ]
        output = task.output if isinstance(task.output, dict) else {}
        result = output.get("result") if isinstance(output.get("result"), dict) else {}
        return {
            "demo": demo,
            "status": "completed" if task.status == "COMPLETED" else task.status,
            "task_id": str(task.id),
            "task_status": task.status,
            "approval_id": approval_id,
            "agent_code": agent.code,
            "answer": result.get("answer") or output.get("summary"),
            "ticket_no": result.get("ticket_no"),
            "tool_codes": tool_codes,
            "systems_touched": ["cs-customers", "cs-orders", "cs-logistics", "cs-tickets"],
            "next_steps": (
                ["打开任务与 Trace"]
                if task.status == "COMPLETED"
                else ["在审批中心批准回复客户", "或 Demo 勾选自动批准"]
            ),
        }

    def _run_inquiry(
        self,
        demo: dict[str, Any],
        *,
        user: User,
        auto_approve: bool,
    ) -> dict[str, Any]:
        agent = self._agent_by_code("sales-agent")
        task = self._tasks.create_task(
            title=demo["prompt"],
            user_id=user.id,
            agent_id=agent.id,
            description="Stage12 Demo 1 客户询盘",
            risk_level="R4",
            input_data={
                "query": demo["prompt"],
                "customer": "ACME",
                "product": "X100",
                "quantity": 500,
                "demo": "inquiry",
            },
            auto_start=True,
        )
        approval_id = None
        if task.status == "WAITING_APPROVAL" and auto_approve:
            pending = [
                item
                for item in self._approvals.list_approvals(status="pending")
                if item.task_id == task.id
            ]
            if pending:
                approval = self._approvals.approve(
                    pending[0].id,
                    approver_id=user.id,
                    comment="Demo 自动批准发送客户",
                )
                approval_id = str(approval.id)
                task = self._tasks.get_task(task.id)

        timeline = self._tasks.timeline(task.id)
        tool_codes = [
            event.get("tool_code")
            for event in timeline
            if event.get("kind") == "tool_call" and event.get("tool_code")
        ]
        trace = self._observability.get_trace_by_root(root_type="task", root_id=task.id)

        return {
            "demo": demo,
            "status": "completed" if task.status == "COMPLETED" else "waiting_approval",
            "task_id": str(task.id),
            "task_status": task.status,
            "approval_id": approval_id,
            "agent_code": agent.code,
            "tool_codes": tool_codes,
            "systems_touched": ["mock-crm", "mock-erp"],
            "trace_id": str(trace.id) if trace else None,
            "next_steps": (
                []
                if task.status == "COMPLETED"
                else ["在审批中心批准 CRM.sendMessage", "查看 Task Timeline / Trace"]
            ),
        }

    def _run_supplier_risk(self, demo: dict[str, Any], *, user: User) -> dict[str, Any]:
        result = self._events.publish(
            type="erp.supplier.delayed",
            source="mock-erp",
            subject_type="supplier",
            subject_id="SUP-A",
            payload={
                "supplier": "Supplier A",
                "supplier_source_id": "SUP-A",
                "delay_days": 7,
                "impacted_orders": ["SO-10291"],
                "reason": "原料到货延期",
                "product": "X100",
                "demo": "supplier-risk",
            },
            user_id=user.id,
            dispatch=True,
        )
        dispatches = result.get("dispatches") or []
        workflow_run_id = None
        task_id = None
        task_status = None
        tool_codes: list[str] = []
        for item in dispatches:
            if item.get("workflow_run_id"):
                workflow_run_id = item["workflow_run_id"]

        if workflow_run_id:
            run = WorkflowEngine(self._session).get_run(UUID(str(workflow_run_id)))
            steps = (run.result or {}).get("steps") or []
            for step in steps:
                if step.get("task_id"):
                    task_id = step["task_id"]
                    task_status = step.get("task_status")
                    timeline = self._tasks.timeline(UUID(str(task_id)))
                    tool_codes = [
                        event.get("tool_code")
                        for event in timeline
                        if event.get("kind") == "tool_call" and event.get("tool_code")
                    ]

        return {
            "demo": demo,
            "status": "completed",
            "event": result.get("event"),
            "dispatches": dispatches,
            "workflow_run_id": workflow_run_id,
            "task_id": task_id,
            "task_status": task_status,
            "tool_codes": tool_codes,
            "systems_touched": ["mock-erp", "mock-oa"],
            "next_steps": ["查看自动化工作流运行记录", "打开 SCM Task Timeline"],
        }

    def _run_knowledge_qa(self, demo: dict[str, Any], *, user: User) -> dict[str, Any]:
        agent = self._agent_by_code("knowledge-agent")
        context = ContextService(self._session).build(
            user=user,
            user_permissions=sorted(user.permission_keys()),
            agent_id=agent.id,
            query=demo["prompt"],
        )
        task = self._tasks.create_task(
            title=demo["prompt"],
            user_id=user.id,
            agent_id=agent.id,
            description="Stage12 Demo 3 知识问答",
            risk_level="R1",
            input_data={
                "query": demo["prompt"],
                "question": demo["prompt"],
                "demo": "knowledge-qa",
            },
            auto_start=True,
        )
        answer = None
        sources: list[dict[str, Any]] = []
        output = task.output if isinstance(task.output, dict) else {}
        if output.get("summary"):
            answer = output.get("summary")
        result = output.get("result") if isinstance(output.get("result"), dict) else {}
        if result.get("answer"):
            answer = result.get("answer")
        if isinstance(output.get("sources"), list):
            sources = list(output.get("sources") or [])
        if not answer:
            # Legacy context-shaped output fallback
            output_context = output.get("context")
            if isinstance(output_context, dict):
                for value in output_context.values():
                    if isinstance(value, dict) and value.get("answer"):
                        answer = value.get("answer")
                        sources = value.get("sources") or []
        timeline = self._tasks.timeline(task.id)
        return {
            "demo": demo,
            "status": "completed" if task.status == "COMPLETED" else task.status,
            "task_id": str(task.id),
            "task_status": task.status,
            "agent_code": agent.code,
            "answer": answer,
            "sources": sources,
            "context_knowledge_hits": sum(len(item.hits or []) for item in context.knowledge),
            "context_business_objects": len(context.business_objects),
            "systems_touched": ["knowledge", "business-object"],
            "timeline_kinds": sorted(
                {event.get("kind") for event in timeline if event.get("kind")}
            ),
            "next_steps": ["打开 Task 查看检索 hits 与来源"],
        }

    def _run_ops_analytics(self, demo: dict[str, Any], *, user: User) -> dict[str, Any]:
        agent = self._agent_by_code("data-agent")
        task = self._tasks.create_task(
            title=demo["prompt"],
            user_id=user.id,
            agent_id=agent.id,
            description="Stage16 Demo 4 运营数据分析",
            risk_level="R2",
            input_data={
                "query": demo["prompt"],
                "demo": "ops-analytics",
            },
            auto_start=True,
        )
        output = task.output if isinstance(task.output, dict) else {}
        result = output.get("result") if isinstance(output.get("result"), dict) else {}
        answer = result.get("answer") or output.get("summary")
        metrics = result.get("metrics") if isinstance(result.get("metrics"), dict) else {}
        recommendations = list(result.get("recommendations") or output.get("actions") or [])
        timeline = self._tasks.timeline(task.id)
        tool_codes = [
            event.get("tool_code")
            for event in timeline
            if event.get("kind") == "tool_call" and event.get("tool_code")
        ]
        return {
            "demo": demo,
            "status": "completed" if task.status == "COMPLETED" else task.status,
            "task_id": str(task.id),
            "task_status": task.status,
            "agent_code": agent.code,
            "answer": answer,
            "metrics": metrics,
            "recommendations": recommendations,
            "tool_codes": tool_codes,
            "systems_touched": ["cs-orders", "cs-tickets", "cs-logistics"],
            "timeline_kinds": sorted(
                {event.get("kind") for event in timeline if event.get("kind")}
            ),
            "next_steps": ["打开 Task Timeline 查看统计 Tools", "业务中心 → 运营分析 看指标面板"],
        }

    def _run_competitor_research(self, demo: dict[str, Any], *, user: User) -> dict[str, Any]:
        agent = self._agent_by_code("research-agent")
        task = self._tasks.create_task(
            title=demo["prompt"],
            user_id=user.id,
            agent_id=agent.id,
            description="Stage17 Demo 5 竞品市场研究",
            risk_level="R2",
            input_data={
                "query": demo["prompt"],
                "demo": "competitor-research",
            },
            auto_start=True,
        )
        output = task.output if isinstance(task.output, dict) else {}
        result = output.get("result") if isinstance(output.get("result"), dict) else {}
        answer = result.get("answer") or output.get("summary")
        sources = list(output.get("sources") or [])
        timeline = self._tasks.timeline(task.id)
        tool_codes = [
            event.get("tool_code")
            for event in timeline
            if event.get("kind") == "tool_call" and event.get("tool_code")
        ]
        return {
            "demo": demo,
            "status": "completed" if task.status == "COMPLETED" else task.status,
            "task_id": str(task.id),
            "task_status": task.status,
            "agent_code": agent.code,
            "answer": answer,
            "sources": sources,
            "report": result.get("report"),
            "recommendations": list(result.get("recommendations") or []),
            "tool_codes": tool_codes,
            "systems_touched": ["web-search"],
            "timeline_kinds": sorted(
                {event.get("kind") for event in timeline if event.get("kind")}
            ),
            "next_steps": ["打开 Task 查看研究报告与 sources"],
        }

    def _run_content_draft(
        self,
        demo: dict[str, Any],
        *,
        user: User,
        auto_approve: bool,
    ) -> dict[str, Any]:
        agent = self._agent_by_code("content-agent")
        task = self._tasks.create_task(
            title=demo["prompt"],
            user_id=user.id,
            agent_id=agent.id,
            description="Stage19 Demo 内容运营成稿",
            risk_level="R4",
            input_data={
                "query": demo["prompt"],
                "brief": demo["prompt"],
                "channel": "wechat",
                "product": "X100",
                "title": "X100 种草文案",
                "demo": "content-draft",
            },
            auto_start=True,
        )
        approval_id = None
        if task.status == "WAITING_APPROVAL" and auto_approve:
            pending = [
                item
                for item in self._approvals.list_approvals(status="pending")
                if item.task_id == task.id
            ]
            if pending:
                approval = self._approvals.approve(
                    pending[0].id,
                    approver_id=user.id,
                    comment="Demo 自动批准发布内容",
                )
                approval_id = str(approval.id)
                task = self._tasks.get_task(task.id)
        elif task.status == "WAITING_APPROVAL":
            pending = [
                item
                for item in self._approvals.list_approvals(status="pending")
                if item.task_id == task.id
            ]
            if pending:
                approval_id = str(pending[0].id)

        timeline = self._tasks.timeline(task.id)
        tool_codes = [
            event.get("tool_code")
            for event in timeline
            if event.get("kind") == "tool_call" and event.get("tool_code")
        ]
        output = task.output if isinstance(task.output, dict) else {}
        result = output.get("result") if isinstance(output.get("result"), dict) else {}
        return {
            "demo": demo,
            "status": "completed" if task.status == "COMPLETED" else task.status,
            "task_id": str(task.id),
            "task_status": task.status,
            "approval_id": approval_id,
            "agent_code": agent.code,
            "answer": result.get("answer") or output.get("summary"),
            "draft_no": result.get("draft_no"),
            "tool_codes": tool_codes,
            "systems_touched": ["content-drafts"],
            "next_steps": (
                ["打开任务查看已发布草稿"]
                if task.status == "COMPLETED"
                else ["在审批中心批准发布", "或 Demo 一键含审批"]
            ),
        }

    def _run_meeting_minutes(self, demo: dict[str, Any], *, user: User) -> dict[str, Any]:
        agent = self._agent_by_code("meeting-agent")
        transcript = (
            "周会记录：\n"
            "1. 确认 Q4 促销方案方向\n"
            "2. 待办-张敏负责物料，跟进渠道资源\n"
            "3. 行动项：王伟对接KA，DDL 本周五\n"
        )
        task = self._tasks.create_task(
            title=demo["prompt"][:120],
            user_id=user.id,
            agent_id=agent.id,
            description="Stage19 Demo 会议纪要",
            risk_level="R2",
            input_data={
                "query": demo["prompt"],
                "title": "Q4 促销周会",
                "transcript": transcript,
                "demo": "meeting-minutes",
            },
            auto_start=True,
        )
        timeline = self._tasks.timeline(task.id)
        tool_codes = [
            event.get("tool_code")
            for event in timeline
            if event.get("kind") == "tool_call" and event.get("tool_code")
        ]
        output = task.output if isinstance(task.output, dict) else {}
        result = output.get("result") if isinstance(output.get("result"), dict) else {}
        return {
            "demo": demo,
            "status": "completed" if task.status == "COMPLETED" else task.status,
            "task_id": str(task.id),
            "task_status": task.status,
            "agent_code": agent.code,
            "answer": result.get("answer") or output.get("summary"),
            "meeting_no": result.get("meeting_no"),
            "action_items": result.get("action_items") or [],
            "tool_codes": tool_codes,
            "systems_touched": ["meeting-records"],
            "next_steps": ["打开 Task 查看纪要与行动项"],
        }
