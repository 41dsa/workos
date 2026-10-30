from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError
from domain.workflow.entities import Workflow, WorkflowRun
from infrastructure.db.models.agent import AgentModel
from infrastructure.db.models.workflow import WorkflowModel, WorkflowRunModel
from services.task_engine.engine import TaskEngine


class WorkflowEngine:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._tasks = TaskEngine(session)

    def list_workflows(self) -> list[Workflow]:
        rows = list(self._session.scalars(select(WorkflowModel).order_by(WorkflowModel.code)).all())
        return [self._to_workflow(row) for row in rows]

    def get_workflow(self, workflow_id: UUID) -> Workflow:
        model = self._session.get(WorkflowModel, workflow_id)
        if model is None:
            raise NotFoundError("Workflow 不存在")
        return self._to_workflow(model)

    def create_workflow(
        self,
        *,
        name: str,
        code: str,
        description: str | None = None,
        trigger_type: str = "manual",
        trigger_config: dict | None = None,
        definition: dict | None = None,
        created_by: UUID | None = None,
        status: str = "active",
    ) -> Workflow:
        existing = self._session.scalar(select(WorkflowModel).where(WorkflowModel.code == code))
        if existing is not None:
            raise ValidationFailedError(f"Workflow code 已存在: {code}")
        model = WorkflowModel(
            id=uuid4(),
            name=name,
            code=code,
            description=description,
            trigger_type=trigger_type,
            trigger_config=trigger_config or {},
            definition=definition or {"steps": []},
            status=status,
            created_by=created_by,
        )
        self._session.add(model)
        self._session.commit()
        self._session.refresh(model)
        return self._to_workflow(model)

    def list_runs(self, *, workflow_id: UUID | None = None) -> list[WorkflowRun]:
        statement = select(WorkflowRunModel).order_by(WorkflowRunModel.created_at.desc())
        if workflow_id is not None:
            statement = statement.where(WorkflowRunModel.workflow_id == workflow_id)
        return [self._to_run(row) for row in self._session.scalars(statement).all()]

    def get_run(self, run_id: UUID) -> WorkflowRun:
        model = self._session.get(WorkflowRunModel, run_id)
        if model is None:
            raise NotFoundError("Workflow run 不存在")
        return self._to_run(model)

    def start_run(
        self,
        workflow_id: UUID,
        *,
        context: dict[str, Any] | None = None,
        trigger_event_id: UUID | None = None,
        user_id: UUID | None = None,
    ) -> WorkflowRun:
        workflow = self._session.get(WorkflowModel, workflow_id)
        if workflow is None:
            raise NotFoundError("Workflow 不存在")
        if workflow.status != "active":
            raise ValidationFailedError(f"Workflow 状态不可运行: {workflow.status}")

        run = WorkflowRunModel(
            id=uuid4(),
            workflow_id=workflow.id,
            status="RUNNING",
            trigger_event_id=trigger_event_id,
            context=context or {},
            started_at=datetime.now(UTC),
        )
        self._session.add(run)
        self._session.flush()

        step_results: list[dict[str, Any]] = []
        definition = workflow.definition or {}
        steps = definition.get("steps") or []
        try:
            for step in steps:
                step_result = self._execute_step(
                    step=step,
                    context=run.context,
                    user_id=user_id,
                )
                step_results.append(step_result)
                run.context = {
                    **(run.context or {}),
                    step.get("id", f"step_{len(step_results)}"): step_result,
                }
                self._session.flush()

            run.status = "COMPLETED"
            run.result = {"steps": step_results, "summary": "workflow completed"}
            run.completed_at = datetime.now(UTC)
            self._session.commit()
            self._session.refresh(run)
            return self._to_run(run)
        except Exception as exc:  # noqa: BLE001
            run.status = "FAILED"
            run.result = {"steps": step_results, "error": str(exc)}
            run.completed_at = datetime.now(UTC)
            self._session.commit()
            raise

    def _execute_step(
        self,
        *,
        step: dict[str, Any],
        context: dict[str, Any],
        user_id: UUID | None,
    ) -> dict[str, Any]:
        step_type = step.get("type") or "notify"
        title = step.get("title") or step.get("id") or step_type

        if step_type == "agent_task":
            agent_code = step.get("agent_code")
            agent = None
            if agent_code:
                agent = self._session.scalar(select(AgentModel).where(AgentModel.code == agent_code))
            if agent is None and step.get("agent_id"):
                agent = self._session.get(AgentModel, UUID(str(step["agent_id"])))
            if agent is None:
                raise ValidationFailedError(f"Workflow step 缺少 Agent: {title}")
            if user_id is None:
                raise ValidationFailedError("Workflow agent_task 需要 user_id")
            payload = {
                **(context.get("event_payload") or {}),
                **(step.get("input") or {}),
                "workflow_step": title,
            }
            task = self._tasks.create_task(
                title=str(step.get("task_title") or title),
                user_id=user_id,
                agent_id=agent.id,
                description=str(step.get("description") or ""),
                risk_level=str(step.get("risk_level") or agent.risk_level or "R3"),
                input_data=payload,
                auto_start=True,
            )
            return {
                "type": step_type,
                "title": title,
                "status": "completed",
                "task_id": str(task.id),
                "task_status": task.status,
            }

        if step_type == "notify":
            from adapters.enterprise.tool_mesh import execute_enterprise_tool

            event_payload = context.get("event_payload") if isinstance(context.get("event_payload"), dict) else {}
            oa_result = execute_enterprise_tool(
                "OA.notify",
                {
                    "channel": step.get("channel") or "inbox",
                    "message": step.get("message"),
                    **event_payload,
                },
                context={"input": event_payload},
            )
            return {
                "type": step_type,
                "title": title,
                "status": "completed",
                "channel": oa_result.get("channel") or step.get("channel") or "inbox",
                "message": oa_result.get("message")
                or step.get("message")
                or f"已通知：{event_payload.get('supplier') or '相关方'}",
                "oa": oa_result,
            }

        return {"type": step_type, "title": title, "status": "completed"}

    def _to_workflow(self, model: WorkflowModel) -> Workflow:
        return Workflow(
            id=model.id,
            name=model.name,
            code=model.code,
            description=model.description,
            trigger_type=model.trigger_type,
            trigger_config=model.trigger_config or {},
            definition=model.definition or {},
            status=model.status,
            created_by=model.created_by,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def _to_run(self, model: WorkflowRunModel) -> WorkflowRun:
        return WorkflowRun(
            id=model.id,
            workflow_id=model.workflow_id,
            status=model.status,
            trigger_event_id=model.trigger_event_id,
            context=model.context or {},
            result=model.result,
            started_at=model.started_at,
            completed_at=model.completed_at,
            created_at=model.created_at,
        )
