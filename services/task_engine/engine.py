from __future__ import annotations

from datetime import UTC, datetime
from time import perf_counter
from uuid import UUID

from sqlalchemy.orm import Session

from adapters.enterprise.mock_tools import execute_mock_tool
from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError, WorkOSError
from domain.task.entities import TERMINAL_STATUSES, Task, TaskStatus
from infrastructure.db.models.agent import AgentModel
from infrastructure.db.repositories.task_repository import TaskRepository
from services.approval_service.service import ApprovalService
from services.observability_service.service import ObservabilityService
from services.planner.plan_builder import build_execution_plan, plan_to_dict
from services.policy_service.service import PolicyService


class TaskEngine:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = TaskRepository(session)
        self._policy = PolicyService(session)
        self._approvals = ApprovalService(session)
        self._observability = ObservabilityService(session)

    def create_task(
        self,
        *,
        title: str,
        user_id: UUID,
        agent_id: UUID | None = None,
        description: str | None = None,
        risk_level: str | None = None,
        input_data: dict | None = None,
        auto_start: bool = True,
    ) -> Task:
        if agent_id is not None and self._session.get(AgentModel, agent_id) is None:
            raise NotFoundError("Agent 不存在")

        task = self._repo.create_task(
            title=title,
            user_id=user_id,
            agent_id=agent_id,
            description=description,
            risk_level=risk_level,
            input_data=input_data,
        )
        self._session.flush()
        if auto_start:
            task = self.start_task(task.id)
        else:
            self._session.commit()
        return task

    def get_task(self, task_id: UUID) -> Task:
        task = self._repo.get_task(task_id)
        if task is None:
            raise NotFoundError("Task 不存在")
        return task

    def list_tasks(self, *, user_id: UUID | None = None) -> list[Task]:
        return self._repo.list_tasks(user_id=user_id)

    def start_task(self, task_id: UUID) -> Task:
        model = self._require_task_model(task_id)
        if model.status not in {TaskStatus.CREATED, TaskStatus.QUEUED, TaskStatus.RETRYING}:
            raise ValidationFailedError(f"任务状态 {model.status} 不可启动")

        agent_code = None
        if model.agent_id is not None:
            agent = self._session.get(AgentModel, model.agent_id)
            agent_code = agent.code if agent else None

        plan = build_execution_plan(
            task_id=str(model.id),
            agent_code=agent_code,
            input_data=model.input or {},
        )
        plan.status = "running"
        plan_dict = plan_to_dict(plan)

        model.status = TaskStatus.QUEUED
        model.started_at = model.started_at or datetime.now(UTC)
        model.current_step = "排队中"
        self._session.flush()

        attempt = self._repo.next_attempt(model.id)
        execution = self._repo.create_execution(
            task_id=model.id,
            attempt=attempt,
            status=TaskStatus.RUNNING,
            plan=plan_dict,
            context={"agent_code": agent_code, "input": model.input or {}},
        )

        model.status = TaskStatus.RUNNING
        model.current_step = plan.steps[0].title if plan.steps else None
        self._session.flush()

        return self._run_execution(task_id=model.id, execution_id=execution.id)

    def pause_task(self, task_id: UUID) -> Task:
        model = self._require_task_model(task_id)
        if model.status not in {TaskStatus.RUNNING, TaskStatus.WAITING_APPROVAL}:
            raise ValidationFailedError(f"任务状态 {model.status} 不可暂停")
        model.status = TaskStatus.PAUSED
        model.current_step = "已暂停"
        self._session.commit()
        return self.get_task(task_id)

    def resume_task(self, task_id: UUID) -> Task:
        model = self._require_task_model(task_id)
        if model.status == TaskStatus.WAITING_APPROVAL:
            raise ValidationFailedError("等待审批中的任务请通过 Approval API 批准后继续")
        if model.status != TaskStatus.PAUSED:
            raise ValidationFailedError(f"任务状态 {model.status} 不可恢复")

        execution = self._repo.get_latest_execution_model(task_id)
        if execution is None:
            raise WorkOSError("EXECUTION_MISSING", "缺少执行记录", status_code=409)
        model.status = TaskStatus.RUNNING
        self._session.flush()
        return self._run_execution(task_id=task_id, execution_id=execution.id, resume=True)

    def continue_after_approval(
        self,
        task_id: UUID,
        *,
        modified_action: dict | None = None,
    ) -> Task:
        execution = self._repo.get_latest_execution_model(task_id)
        if execution is None:
            raise WorkOSError("EXECUTION_MISSING", "缺少执行记录", status_code=409)
        model = self._require_task_model(task_id)
        if model.status != TaskStatus.WAITING_APPROVAL:
            raise ValidationFailedError(f"任务状态 {model.status} 不是等待审批")
        context = dict(execution.context or {})
        context["approval_granted"] = True
        if modified_action is not None:
            context["modified_action"] = modified_action
        execution.context = context
        model.status = TaskStatus.RUNNING
        self._session.flush()
        return self._run_execution(task_id=task_id, execution_id=execution.id, resume=True)

    def mark_rejected(self, task_id: UUID, *, comment: str | None = None) -> Task:
        model = self._require_task_model(task_id)
        model.status = TaskStatus.CANCELLED
        model.completed_at = datetime.now(UTC)
        model.current_step = "审批已拒绝"
        model.output = {"rejected": True, "comment": comment}
        execution = self._repo.get_latest_execution_model(task_id)
        if execution is not None:
            execution.status = TaskStatus.CANCELLED
            execution.completed_at = datetime.now(UTC)
            execution.result = model.output
        self._session.commit()
        return self.get_task(task_id)

    def cancel_task(self, task_id: UUID) -> Task:
        model = self._require_task_model(task_id)
        if model.status in TERMINAL_STATUSES:
            raise ValidationFailedError(f"任务状态 {model.status} 不可取消")
        model.status = TaskStatus.CANCELLED
        model.completed_at = datetime.now(UTC)
        model.current_step = "已取消"
        execution = self._repo.get_latest_execution_model(task_id)
        if execution is not None and execution.status not in TERMINAL_STATUSES:
            execution.status = TaskStatus.CANCELLED
            execution.completed_at = datetime.now(UTC)
        self._session.commit()
        return self.get_task(task_id)

    def retry_task(self, task_id: UUID) -> Task:
        model = self._require_task_model(task_id)
        if model.status not in {TaskStatus.FAILED, TaskStatus.CANCELLED, TaskStatus.COMPLETED}:
            raise ValidationFailedError(f"任务状态 {model.status} 不可重试")
        model.status = TaskStatus.RETRYING
        model.completed_at = None
        model.output = None
        model.current_step = "重试中"
        self._session.flush()
        return self.start_task(task_id)

    def list_executions(self, task_id: UUID):
        self._require_task_model(task_id)
        return self._repo.list_executions(task_id)

    def timeline(self, task_id: UUID) -> list[dict]:
        self._require_task_model(task_id)
        execution = self._repo.get_latest_execution_model(task_id)
        events: list[dict] = []
        if execution and execution.plan:
            for step in execution.plan.get("steps", []):
                events.append(
                    {
                        "kind": "plan_step",
                        "step_id": step.get("id"),
                        "title": step.get("title"),
                        "type": step.get("type"),
                        "status": step.get("status"),
                        "risk_level": step.get("riskLevel"),
                        "tool_code": step.get("toolCode"),
                        "output": step.get("output"),
                    }
                )
        for call in self._repo.list_tool_calls(task_id):
            events.append(
                {
                    "kind": "tool_call",
                    "id": str(call.id),
                    "step_id": call.step_id,
                    "tool_code": call.tool_code,
                    "status": call.status,
                    "duration_ms": call.duration_ms,
                    "output": call.output,
                    "error": call.error,
                }
            )
        return events

    def _run_execution(self, *, task_id: UUID, execution_id: UUID, resume: bool = False) -> Task:
        model = self._require_task_model(task_id)
        execution = self._repo.get_execution(execution_id)
        if execution is None:
            raise WorkOSError("EXECUTION_MISSING", "缺少执行记录", status_code=409)

        plan = execution.plan or {"steps": []}
        steps = plan.get("steps", [])
        context = dict(execution.context or {})
        agent = self._session.get(AgentModel, model.agent_id) if model.agent_id else None
        runtime_id = agent.runtime_id if agent else None
        agent_code = agent.code if agent else None

        try:
            for step in steps:
                if resume and step.get("status") in {"completed", "skipped"}:
                    continue
                if model.status == TaskStatus.PAUSED:
                    break

                step["status"] = "running"
                model.current_step = step.get("title") or step.get("id")
                execution.plan = plan
                self._session.flush()

                risk_level = step.get("riskLevel") or "R1"
                action_type = step.get("toolCode") or step.get("title") or step.get("id")
                risk = self._policy.evaluate_risk(
                    action_type=str(action_type),
                    risk_level=str(risk_level),
                )
                if risk.requires_approval and not context.get("approval_granted"):
                    step["status"] = "waiting"
                    model.status = TaskStatus.WAITING_APPROVAL
                    model.risk_level = risk.risk_level.value
                    model.current_step = step.get("title") or step.get("id")
                    execution.status = TaskStatus.WAITING_APPROVAL
                    execution.plan = plan
                    execution.context = context
                    self._approvals.create_approval(
                        task_id=task_id,
                        execution_id=execution_id,
                        action_type=str(action_type),
                        risk_level=risk.risk_level.value,
                        reason=risk.reason,
                        proposed_action={
                            "step_id": step.get("id"),
                            "title": step.get("title"),
                            "type": step.get("type"),
                            "tool_code": step.get("toolCode"),
                            "risk_level": risk.risk_level.value,
                        },
                        impact={
                            "task_id": str(task_id),
                            "customer": (model.input or {}).get("customer"),
                            "product": (model.input or {}).get("product"),
                            "quantity": (model.input or {}).get("quantity"),
                        },
                    )
                    self._session.commit()
                    self._safe_rebuild_trace(task_id)
                    return self.get_task(task_id)

                output = self._execute_step(
                    step=step,
                    context=context,
                    task_id=task_id,
                    execution_id=execution_id,
                    runtime_id=runtime_id,
                    agent_code=agent_code,
                )
                step["status"] = "completed"
                step["output"] = output
                context[step["id"]] = output
                execution.plan = plan
                execution.context = context
                self._session.flush()

            if model.status == TaskStatus.PAUSED:
                execution.plan = plan
                execution.context = context
                self._session.commit()
                self._safe_rebuild_trace(task_id)
                return self.get_task(task_id)

            model.status = TaskStatus.COMPLETED
            model.completed_at = datetime.now(UTC)
            model.current_step = "已完成"
            model.output = {
                "summary": "Task completed",
                "steps_completed": len([s for s in steps if s.get("status") == "completed"]),
                "context": context,
            }
            execution.status = TaskStatus.COMPLETED
            execution.result = model.output
            execution.completed_at = datetime.now(UTC)
            plan["status"] = "completed"
            execution.plan = plan
            self._session.commit()
            self._safe_rebuild_trace(task_id)
            return self.get_task(task_id)
        except Exception as exc:  # noqa: BLE001 - convert to task failure state
            model.status = TaskStatus.FAILED
            model.completed_at = datetime.now(UTC)
            model.current_step = "已失败"
            execution.status = TaskStatus.FAILED
            execution.error = {"message": str(exc), "type": type(exc).__name__}
            execution.completed_at = datetime.now(UTC)
            self._session.commit()
            self._safe_rebuild_trace(task_id)
            raise WorkOSError("TASK_FAILED", str(exc), status_code=500) from exc

    def _execute_step(
        self,
        *,
        step: dict,
        context: dict,
        task_id: UUID,
        execution_id: UUID,
        runtime_id: UUID | None = None,
        agent_code: str | None = None,
    ) -> dict:
        step_type = step.get("type")
        tool_code = step.get("toolCode")
        started = datetime.now(UTC)
        timer = perf_counter()

        if step_type == "tool" and tool_code:
            output = execute_mock_tool(
                tool_code,
                {"context": context},
                session=self._session,
            )
            duration_ms = int((perf_counter() - timer) * 1000)
            self._repo.add_tool_call(
                task_id=task_id,
                execution_id=execution_id,
                step_id=step.get("id"),
                tool_code=tool_code,
                status="success",
                input_data={"context_keys": list(context.keys())},
                output=output,
                duration_ms=duration_ms,
                started_at=started,
                completed_at=datetime.now(UTC),
            )
            return output

        if step_type == "skill":
            return self._execute_skill_step(step=step, context=context, agent_code=agent_code)

        if step_type == "retrieval":
            from services.knowledge_service.service import KnowledgeService

            knowledge = KnowledgeService(self._session)
            query = str(
                (context.get("input") or {}).get("query")
                or (context.get("input") or {}).get("question")
                or step.get("title")
                or ""
            )
            hits: list[dict] = []
            for space in knowledge.list_spaces():
                for hit in knowledge.search(space.id, query=query, limit=3, mode="hybrid"):
                    hits.append(
                        {
                            "space_id": str(space.id),
                            "space_name": space.name,
                            "document_name": hit.document_name,
                            "content": hit.content,
                            "score": hit.score,
                            "method": hit.method,
                        }
                    )
            hits.sort(key=lambda item: item["score"], reverse=True)
            return {
                "retrieval": step.get("title"),
                "status": "completed",
                "query": query,
                "hits": hits[:5],
            }

        if step_type == "reasoning" and runtime_id is not None:
            from services.runtime_gateway.gateway import RuntimeGateway

            result = RuntimeGateway(self._session).execute_sync(
                runtime_id,
                input_data={
                    "query": step.get("title"),
                    "text": step.get("title"),
                    "step_id": step.get("id"),
                    "task_input": context.get("input") or {},
                },
                context={
                    "agent_code": agent_code,
                    "step_type": step_type,
                    "context_keys": list(context.keys()),
                    "user_id": str(
                        context.get("user_id")
                        or (context.get("user") or {}).get("id")
                        or "workos"
                    ),
                },
            )
            return {
                "reasoning": step.get("title"),
                "status": result.status,
                "provider": result.provider,
                "runtime": result.output,
                "error": result.error,
                "duration_ms": result.duration_ms,
            }

        return {"reasoning": step.get("title"), "status": "completed"}

    def _execute_skill_step(
        self,
        *,
        step: dict,
        context: dict,
        agent_code: str | None,
    ) -> dict:
        title = str(step.get("title") or "")
        task_input = context.get("input") if isinstance(context.get("input"), dict) else {}

        if agent_code == "knowledge-agent" or "回答" in title or "出处" in title:
            hits: list[dict] = []
            for value in context.values():
                if isinstance(value, dict) and isinstance(value.get("hits"), list):
                    hits.extend(value["hits"])
            sources = [
                {
                    "document_name": hit.get("document_name"),
                    "space_name": hit.get("space_name"),
                    "score": hit.get("score"),
                    "excerpt": str(hit.get("content") or "")[:180],
                }
                for hit in hits[:5]
            ]
            top = sources[0] if sources else None
            answer = (
                f"根据企业知识库，{task_input.get('query') or task_input.get('question') or '该问题'}："
                f"{top['excerpt']}"
                if top
                else "未检索到足够知识，建议补充售后政策文档。"
            )
            return {
                "skill": title,
                "status": "completed",
                "answer": answer,
                "sources": sources,
                "recommendation": "已生成带来源的回答",
            }

        if agent_code == "scm-agent" or "风险" in title:
            orders_out = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "ERP.getOrders"
                ),
                {},
            )
            inventory_out = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "ERP.getInventory"
                ),
                {},
            )
            order_count = int(orders_out.get("count") or len(orders_out.get("orders") or []))
            available = inventory_out.get("available_qty")
            delay_days = task_input.get("delay_days") or 7
            risk = "high" if order_count > 0 and delay_days >= 7 else "medium"
            return {
                "skill": title,
                "status": "completed",
                "risk": risk,
                "impacted_order_count": order_count,
                "available_qty": available,
                "recommendation": (
                    f"供应商延期 {delay_days} 天，影响 {order_count} 笔订单；"
                    f"建议采购启动备选供应商并锁定库存 {available}."
                ),
            }

        if "报价" in title:
            price = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "ERP.getPrice"
                ),
                {},
            )
            inventory = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "ERP.getInventory"
                ),
                {},
            )
            quantity = int(task_input.get("quantity") or 500)
            unit_price = int(price.get("unit_price") or 12800)
            available = int(inventory.get("available_qty") or 0)
            return {
                "skill": title,
                "status": "completed",
                "recommendation": "可报价" if available >= quantity else "库存不足，建议分批发货",
                "quote": {
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "amount": quantity * unit_price,
                    "currency": price.get("currency") or "CNY",
                    "available_qty": available,
                },
            }

        return {
            "skill": title,
            "status": "completed",
            "recommendation": "已完成",
        }

    def _require_task_model(self, task_id: UUID):
        model = self._repo.get_task_model(task_id)
        if model is None:
            raise NotFoundError("Task 不存在")
        return model

    def _safe_rebuild_trace(self, task_id: UUID) -> None:
        try:
            self._observability.rebuild_from_task(task_id)
            self._session.commit()
        except Exception:  # noqa: BLE001 - observability must not break task path
            self._session.rollback()
