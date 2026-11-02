from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError
from domain.observability.entities import ObservabilityMetrics, Trace, TraceSpan
from domain.task.entities import TaskStatus
from infrastructure.db.models.approval import ApprovalModel
from infrastructure.db.models.observability import TraceModel, TraceSpanModel
from infrastructure.db.models.task import TaskExecutionModel, TaskModel, ToolCallModel

class ObservabilityService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_traces(self, *, root_type: str | None = None, limit: int = 50) -> list[Trace]:
        statement = select(TraceModel).order_by(TraceModel.created_at.desc())
        if root_type:
            statement = statement.where(TraceModel.root_type == root_type)
        statement = statement.limit(max(1, min(limit, 200)))
        return [self._to_trace(row, include_spans=False) for row in self._session.scalars(statement).all()]

    def get_trace(self, trace_id: UUID) -> Trace:
        model = self._session.get(TraceModel, trace_id)
        if model is None:
            raise NotFoundError("Trace 不存在")
        return self._to_trace(model, include_spans=True)

    def get_trace_by_root(self, *, root_type: str, root_id: UUID) -> Trace | None:
        model = self._session.scalar(
            select(TraceModel)
            .where(TraceModel.root_type == root_type, TraceModel.root_id == root_id)
            .order_by(TraceModel.created_at.desc())
        )
        if model is None:
            return None
        return self._to_trace(model, include_spans=True)

    def ensure_task_trace(
        self,
        *,
        task_id: UUID,
        name: str,
        metadata: dict[str, Any] | None = None,
    ) -> TraceModel:
        existing = self._session.scalar(
            select(TraceModel).where(
                TraceModel.root_type == "task",
                TraceModel.root_id == task_id,
            )
        )
        if existing is not None:
            return existing
        model = TraceModel(
            id=uuid4(),
            root_type="task",
            root_id=task_id,
            name=name,
            status="running",
            started_at=datetime.now(UTC),
            metadata_=metadata or {},
        )
        self._session.add(model)
        self._session.flush()
        return model

    def add_span(
        self,
        *,
        trace_id: UUID,
        name: str,
        span_type: str,
        parent_span_id: UUID | None = None,
        status: str = "completed",
        duration_ms: int | None = None,
        input_data: dict | None = None,
        output: dict | None = None,
        error: dict | None = None,
        tokens: int | None = None,
        cost: float | None = None,
    ) -> TraceSpanModel:
        started = datetime.now(UTC)
        # Real cost only: default 0 unless caller passes LLM usage-derived values.
        resolved_tokens = int(tokens or 0)
        resolved_cost = float(cost or 0.0)
        span = TraceSpanModel(
            id=uuid4(),
            trace_id=trace_id,
            parent_span_id=parent_span_id,
            name=name,
            span_type=span_type,
            status=status,
            duration_ms=duration_ms,
            input=input_data,
            output=output,
            tokens=resolved_tokens,
            cost=resolved_cost,
            error=error,
            started_at=started,
            completed_at=started if status in {"completed", "failed", "waiting"} else None,
        )
        self._session.add(span)
        self._session.flush()
        return span

    def finalize_trace(self, trace_id: UUID, *, status: str) -> Trace:
        model = self._session.get(TraceModel, trace_id)
        if model is None:
            raise NotFoundError("Trace 不存在")
        spans = list(
            self._session.scalars(select(TraceSpanModel).where(TraceSpanModel.trace_id == trace_id)).all()
        )
        model.status = status
        model.completed_at = datetime.now(UTC)
        if model.started_at:
            model.duration_ms = int((model.completed_at - model.started_at).total_seconds() * 1000)
        model.total_tokens = sum(span.tokens or 0 for span in spans)
        model.total_cost = round(sum(float(span.cost or 0) for span in spans), 6)
        self._session.flush()
        return self._to_trace(model, include_spans=True)

    def rebuild_from_task(self, task_id: UUID) -> Trace:
        task = self._session.get(TaskModel, task_id)
        if task is None:
            raise NotFoundError("Task 不存在")
        existing = self._session.scalar(
            select(TraceModel).where(TraceModel.root_type == "task", TraceModel.root_id == task_id)
        )
        if existing is not None:
            self._session.execute(delete(TraceSpanModel).where(TraceSpanModel.trace_id == existing.id))
            self._session.delete(existing)
            self._session.flush()

        trace = self.ensure_task_trace(
            task_id=task_id,
            name=task.title,
            metadata={"agent_id": str(task.agent_id) if task.agent_id else None},
        )
        from services.observability_service.llm_usage import extract_billing_from_payload

        router = self.add_span(
            trace_id=trace.id,
            name="Agent 路由",
            span_type="router",
            output={"agent_id": str(task.agent_id) if task.agent_id else None},
            duration_ms=12,
            tokens=0,
            cost=0.0,
        )
        planner = self.add_span(
            trace_id=trace.id,
            name="计划器",
            span_type="planner",
            parent_span_id=router.id,
            duration_ms=28,
            tokens=0,
            cost=0.0,
        )
        execution = self._session.scalar(
            select(TaskExecutionModel)
            .where(TaskExecutionModel.task_id == task_id)
            .order_by(TaskExecutionModel.attempt.desc())
        )
        plan_steps = (execution.plan or {}).get("steps", []) if execution else []
        for step in plan_steps:
            step_type = str(step.get("type") or "reasoning")
            span_type = {
                "tool": "tool",
                "skill": "skill",
                "retrieval": "retrieval",
                "approval": "approval",
                "reasoning": "reasoning",
            }.get(step_type, step_type)
            status = step.get("status") or "completed"
            if status == "waiting":
                span_type = "approval"
            step_output = step.get("output") if isinstance(step.get("output"), dict) else {}
            tokens, cost = extract_billing_from_payload(step_output)
            self.add_span(
                trace_id=trace.id,
                name=str(step.get("title") or step.get("id")),
                span_type=span_type,
                parent_span_id=planner.id,
                status="waiting" if status == "waiting" else ("failed" if status == "failed" else "completed"),
                duration_ms=int(step_output.get("duration_ms") or 40),
                input_data={"step_id": step.get("id"), "tool_code": step.get("toolCode")},
                output=step_output,
                tokens=tokens,
                cost=cost,
            )

        tool_title = {
            "CRM.getCustomer": "查询客户",
            "CRM.createOpportunity": "创建商机",
            "CRM.sendMessage": "发送客户",
            "ERP.getProduct": "查询产品",
            "ERP.getInventory": "查询库存",
            "ERP.getPrice": "查询价格",
            "ERP.getOrders": "查询订单",
            "OA.notify": "通知采购",
        }
        # 计划步骤已覆盖业务叙事时，不再并列刷英文 tool_code span，避免 Trace 树重复。
        has_plan_tool_steps = any(str(step.get("type") or "") == "tool" for step in plan_steps)
        if not has_plan_tool_steps:
            for call in self._session.scalars(
                select(ToolCallModel).where(ToolCallModel.task_id == task_id)
            ).all():
                # Plan steps already carry LLM usage; avoid double-counting runtime.* tool_calls.
                if str(call.tool_code or "").startswith("runtime."):
                    call_tokens, call_cost = 0, 0.0
                else:
                    call_tokens, call_cost = extract_billing_from_payload(
                        call.output if isinstance(call.output, dict) else {}
                    )
                self.add_span(
                    trace_id=trace.id,
                    name=tool_title.get(call.tool_code, call.tool_code),
                    span_type="tool",
                    parent_span_id=planner.id,
                    status=call.status or "completed",
                    duration_ms=call.duration_ms,
                    input_data=call.input,
                    output=call.output,
                    error=call.error,
                    tokens=call_tokens,
                    cost=call_cost,
                )

        final_status = "completed" if task.status == TaskStatus.COMPLETED else (
            "waiting" if task.status == TaskStatus.WAITING_APPROVAL else str(task.status).lower()
        )
        return self.finalize_trace(trace.id, status=final_status)

    def metrics(self) -> ObservabilityMetrics:
        task_count = int(self._session.scalar(select(func.count()).select_from(TaskModel)) or 0)
        completed = int(
            self._session.scalar(
                select(func.count()).select_from(TaskModel).where(TaskModel.status == TaskStatus.COMPLETED)
            )
            or 0
        )
        pending_approvals = int(
            self._session.scalar(
                select(func.count()).select_from(ApprovalModel).where(ApprovalModel.status == "pending")
            )
            or 0
        )
        tool_calls = int(self._session.scalar(select(func.count()).select_from(ToolCallModel)) or 0)
        avg_latency = float(
            self._session.scalar(
                select(func.avg(TraceModel.duration_ms)).where(TraceModel.duration_ms.is_not(None))
            )
            or 0.0
        )
        total_tokens = int(
            self._session.scalar(select(func.coalesce(func.sum(TraceModel.total_tokens), 0))) or 0
        )
        total_cost = float(
            self._session.scalar(select(func.coalesce(func.sum(TraceModel.total_cost), 0.0))) or 0.0
        )
        success_rate = (completed / task_count) if task_count else 0.0
        return ObservabilityMetrics(
            task_count=task_count,
            task_success_rate=round(success_rate, 4),
            approval_pending=pending_approvals,
            average_latency_ms=round(avg_latency, 2),
            total_tokens=total_tokens,
            total_cost=round(total_cost, 6),
            tool_call_count=tool_calls,
            agent_success_rate=round(success_rate, 4),
        )

    def _to_trace(self, model: TraceModel, *, include_spans: bool) -> Trace:
        spans: list[TraceSpan] = []
        if include_spans:
            rows = list(
                self._session.scalars(
                    select(TraceSpanModel)
                    .where(TraceSpanModel.trace_id == model.id)
                    .order_by(TraceSpanModel.created_at.asc())
                ).all()
            )
            by_id = {
                row.id: TraceSpan(
                    id=row.id,
                    trace_id=row.trace_id,
                    parent_span_id=row.parent_span_id,
                    name=row.name,
                    span_type=row.span_type,
                    status=row.status,
                    duration_ms=row.duration_ms,
                    input=row.input,
                    output=row.output,
                    tokens=row.tokens or 0,
                    cost=float(row.cost or 0),
                    error=row.error,
                    started_at=row.started_at,
                    completed_at=row.completed_at,
                )
                for row in rows
            }
            roots: list[TraceSpan] = []
            for span in by_id.values():
                if span.parent_span_id and span.parent_span_id in by_id:
                    by_id[span.parent_span_id].children.append(span)
                else:
                    roots.append(span)
            spans = roots
        return Trace(
            id=model.id,
            root_type=model.root_type,
            root_id=model.root_id,
            name=model.name,
            status=model.status,
            started_at=model.started_at,
            completed_at=model.completed_at,
            duration_ms=model.duration_ms,
            total_tokens=model.total_tokens or 0,
            total_cost=float(model.total_cost or 0),
            metadata=model.metadata_ or {},
            spans=spans,
            created_at=model.created_at,
        )
