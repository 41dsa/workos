from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from domain.task.entities import Task, TaskExecution, ToolCallRecord
from infrastructure.db.models.task import TaskExecutionModel, TaskModel, ToolCallModel


def _to_task(model: TaskModel) -> Task:
    return Task(
        id=model.id,
        title=model.title,
        description=model.description,
        agent_id=model.agent_id,
        user_id=model.user_id,
        status=model.status,
        risk_level=model.risk_level,
        input=model.input,
        output=model.output,
        current_step=model.current_step,
        created_at=model.created_at,
        started_at=model.started_at,
        completed_at=model.completed_at,
        updated_at=model.updated_at,
    )


def _to_execution(model: TaskExecutionModel) -> TaskExecution:
    return TaskExecution(
        id=model.id,
        task_id=model.task_id,
        attempt=model.attempt,
        status=model.status,
        plan=model.plan,
        context=model.context,
        result=model.result,
        error=model.error,
        started_at=model.started_at,
        completed_at=model.completed_at,
        created_at=model.created_at,
    )


def _to_tool_call(model: ToolCallModel) -> ToolCallRecord:
    return ToolCallRecord(
        id=model.id,
        task_id=model.task_id,
        execution_id=model.execution_id,
        step_id=model.step_id,
        tool_code=model.tool_code,
        status=model.status,
        input=model.input or {},
        output=model.output,
        error=model.error,
        duration_ms=model.duration_ms,
        started_at=model.started_at,
        completed_at=model.completed_at,
    )


class TaskRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create_task(
        self,
        *,
        title: str,
        user_id: UUID,
        agent_id: UUID | None = None,
        description: str | None = None,
        risk_level: str | None = None,
        input_data: dict | None = None,
    ) -> Task:
        model = TaskModel(
            id=uuid4(),
            title=title,
            description=description,
            agent_id=agent_id,
            user_id=user_id,
            status="CREATED",
            risk_level=risk_level,
            input=input_data or {},
            output=None,
            current_step=None,
        )
        self._session.add(model)
        self._session.flush()
        return _to_task(model)

    def get_task(self, task_id: UUID) -> Task | None:
        model = self._session.get(TaskModel, task_id)
        return _to_task(model) if model else None

    def get_task_model(self, task_id: UUID) -> TaskModel | None:
        return self._session.get(TaskModel, task_id)

    def list_tasks(self, *, user_id: UUID | None = None, limit: int = 50) -> list[Task]:
        statement = select(TaskModel).order_by(TaskModel.created_at.desc()).limit(limit)
        if user_id is not None:
            statement = statement.where(TaskModel.user_id == user_id)
        return [_to_task(model) for model in self._session.scalars(statement).all()]

    def save_task(self, model: TaskModel) -> Task:
        self._session.flush()
        return _to_task(model)

    def create_execution(
        self,
        *,
        task_id: UUID,
        attempt: int,
        status: str,
        plan: dict | None = None,
        context: dict | None = None,
    ) -> TaskExecution:
        model = TaskExecutionModel(
            id=uuid4(),
            task_id=task_id,
            attempt=attempt,
            status=status,
            plan=plan,
            context=context or {},
            started_at=datetime.now(UTC),
        )
        self._session.add(model)
        self._session.flush()
        return _to_execution(model)

    def get_execution(self, execution_id: UUID) -> TaskExecutionModel | None:
        return self._session.get(TaskExecutionModel, execution_id)

    def list_executions(self, task_id: UUID) -> list[TaskExecution]:
        statement = (
            select(TaskExecutionModel)
            .where(TaskExecutionModel.task_id == task_id)
            .order_by(TaskExecutionModel.attempt.asc())
        )
        return [_to_execution(model) for model in self._session.scalars(statement).all()]

    def next_attempt(self, task_id: UUID) -> int:
        current = self._session.scalar(
            select(func.max(TaskExecutionModel.attempt)).where(TaskExecutionModel.task_id == task_id)
        )
        return int(current or 0) + 1

    def add_tool_call(
        self,
        *,
        task_id: UUID,
        execution_id: UUID,
        step_id: str | None,
        tool_code: str,
        status: str,
        input_data: dict,
        output: dict | None = None,
        error: dict | None = None,
        duration_ms: int | None = None,
        started_at: datetime | None = None,
        completed_at: datetime | None = None,
    ) -> ToolCallRecord:
        from infrastructure.utils.json_sanitize import sanitize_for_postgres_json

        model = ToolCallModel(
            id=uuid4(),
            task_id=task_id,
            execution_id=execution_id,
            step_id=step_id,
            tool_code=tool_code,
            status=status,
            input=sanitize_for_postgres_json(input_data),
            output=sanitize_for_postgres_json(output) if output is not None else None,
            error=sanitize_for_postgres_json(error) if error is not None else None,
            duration_ms=duration_ms,
            started_at=started_at,
            completed_at=completed_at,
        )
        self._session.add(model)
        self._session.flush()
        return _to_tool_call(model)

    def list_tool_calls(self, task_id: UUID) -> list[ToolCallRecord]:
        statement = (
            select(ToolCallModel)
            .where(ToolCallModel.task_id == task_id)
            .order_by(ToolCallModel.created_at.asc())
        )
        return [_to_tool_call(model) for model in self._session.scalars(statement).all()]

    def get_latest_execution_model(self, task_id: UUID) -> TaskExecutionModel | None:
        statement = (
            select(TaskExecutionModel)
            .where(TaskExecutionModel.task_id == task_id)
            .options(selectinload(TaskExecutionModel.tool_calls))
            .order_by(TaskExecutionModel.attempt.desc())
            .limit(1)
        )
        return self._session.scalar(statement)
