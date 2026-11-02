from __future__ import annotations

import copy
import re
from datetime import UTC, datetime
from time import perf_counter
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from adapters.enterprise.mock_tools import execute_mock_tool
from adapters.runtime.dify import extract_reply_from_outputs
from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError, WorkOSError
from domain.agent.result_protocol import build_agent_run_result, extract_sources_from_runtime_output
from domain.task.entities import TERMINAL_STATUSES, Task, TaskStatus
from infrastructure.db.models.agent import AgentModel, AgentVersionModel
from infrastructure.db.models.runtime import RuntimeModel, RuntimeResourceModel
from infrastructure.db.models.task import TaskExecutionModel
from infrastructure.db.repositories.task_repository import TaskRepository
from services.approval_service.service import ApprovalService
from services.observability_service.service import ObservabilityService
from services.planner.plan_builder import (
    build_execution_plan,
    enrich_cs_demo_input,
    plan_to_dict,
)
from services.policy_service.service import PolicyService


class TaskEngine:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = TaskRepository(session)
        self._policy = PolicyService(session)
        self._approvals = ApprovalService(session)
        self._observability = ObservabilityService(session)

    @staticmethod
    def _persist_execution_json(
        execution: TaskExecutionModel,
        *,
        plan: dict | None = None,
        context: dict | None = None,
    ) -> None:
        """JSONB in-place mutation is not detected by SQLAlchemy — copy + flag_modified."""
        if plan is not None:
            execution.plan = copy.deepcopy(plan)
            flag_modified(execution, "plan")
        if context is not None:
            execution.context = copy.deepcopy(context)
            flag_modified(execution, "context")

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
        bound_tool_codes: list[str] = []
        tool_risk_levels: dict[str, str] = {}
        version_config: dict = {}
        prompt_profile: dict = {}
        if model.agent_id is not None:
            agent = self._session.get(AgentModel, model.agent_id)
            agent_code = agent.code if agent else None
            version_config, prompt_profile = self._load_agent_runtime_profile(agent)
            bound_tool_codes, tool_risk_levels = self._agent_tool_bindings(agent)

        task_input = dict(model.input or {})
        if agent_code == "customer-service-agent":
            enriched = enrich_cs_demo_input(task_input)
            if enriched != task_input:
                model.input = enriched
                flag_modified(model, "input")
                task_input = enriched
                self._session.flush()

        plan = build_execution_plan(
            task_id=str(model.id),
            agent_code=agent_code,
            input_data=task_input,
            bound_tool_codes=bound_tool_codes,
            version_config=version_config,
            tool_risk_levels=tool_risk_levels,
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
            context={
                "agent_code": agent_code,
                "agent_id": str(model.agent_id) if model.agent_id else None,
                "input": model.input or {},
                **{key: value for key, value in prompt_profile.items() if value},
            },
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
        self._persist_execution_json(execution, context=context)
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
        version_config, prompt_profile = self._load_agent_runtime_profile(agent)
        if version_config:
            context["agent_version_config"] = version_config
        for key, value in prompt_profile.items():
            if value:
                context[key] = value

        try:
            for step in steps:
                if resume and step.get("status") in {"completed", "skipped"}:
                    continue
                if model.status == TaskStatus.PAUSED:
                    break

                step["status"] = "running"
                model.current_step = step.get("title") or step.get("id")
                self._persist_execution_json(execution, plan=plan)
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
                    self._persist_execution_json(execution, plan=plan, context=context)
                    task_input = model.input if isinstance(model.input, dict) else {}
                    draft_reply = next(
                        (
                            str(
                                value.get("reply_content")
                                or value.get("draft_reply")
                                or value.get("content")
                                or ""
                            )
                            for value in context.values()
                            if isinstance(value, dict)
                            and (
                                value.get("skill")
                                or value.get("kind") == "runtime_draft"
                            )
                            and (
                                value.get("reply_content")
                                or value.get("draft_reply")
                                or value.get("content")
                            )
                        ),
                        None,
                    )
                    ticket_no = next(
                        (
                            str(value.get("ticket_no"))
                            for value in context.values()
                            if isinstance(value, dict) and value.get("ticket_no")
                        ),
                        task_input.get("ticket_no"),
                    )
                    draft_no = next(
                        (
                            str(value.get("draft_no"))
                            for value in context.values()
                            if isinstance(value, dict) and value.get("draft_no")
                        ),
                        task_input.get("draft_no"),
                    )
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
                            "ticket_no": ticket_no,
                            "draft_no": draft_no,
                            "draft_reply": draft_reply,
                        },
                        impact={
                            "task_id": str(task_id),
                            "customer": task_input.get("customer") or task_input.get("customer_no"),
                            "product": task_input.get("product"),
                            "quantity": task_input.get("quantity"),
                            "order_no": task_input.get("order_no"),
                            "tracking_no": task_input.get("tracking_no"),
                            "ticket_no": ticket_no,
                            "draft_no": draft_no,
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
                self._persist_execution_json(execution, plan=plan, context=context)
                self._session.flush()

            if model.status == TaskStatus.PAUSED:
                self._persist_execution_json(execution, plan=plan, context=context)
                self._session.commit()
                self._safe_rebuild_trace(task_id)
                return self.get_task(task_id)

            model.status = TaskStatus.COMPLETED
            model.completed_at = datetime.now(UTC)
            model.current_step = "已完成"
            model.output = self._finalize_task_output(
                task_id=task_id,
                execution_id=execution_id,
                agent=agent,
                context=context,
                steps=steps,
            )
            execution.status = TaskStatus.COMPLETED
            execution.result = model.output
            execution.completed_at = datetime.now(UTC)
            plan["status"] = "completed"
            self._persist_execution_json(execution, plan=plan, context=context)
            self._session.commit()
            self._safe_rebuild_trace(task_id)
            return self.get_task(task_id)
        except Exception as exc:  # noqa: BLE001 - convert to task failure state
            self._session.rollback()
            model = self._require_task_model(task_id)
            execution = self._session.get(TaskExecutionModel, execution_id)
            model.status = TaskStatus.FAILED
            model.completed_at = datetime.now(UTC)
            model.current_step = "已失败"
            if execution is not None:
                execution.status = TaskStatus.FAILED
                execution.error = {"message": str(exc)[:2000], "type": type(exc).__name__}
                execution.completed_at = datetime.now(UTC)
            try:
                self._session.commit()
            except Exception:  # noqa: BLE001
                self._session.rollback()
            self._safe_rebuild_trace(task_id)
            raise WorkOSError("TASK_FAILED", str(exc)[:500], status_code=500) from exc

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
            return self._execute_skill_step(
                step=step,
                context=context,
                agent_code=agent_code,
                runtime_id=runtime_id,
            )

        if step_type == "runtime_rag":
            return self._execute_runtime_rag(
                step=step,
                context=context,
                task_id=task_id,
                execution_id=execution_id,
                runtime_id=runtime_id,
                agent_code=agent_code,
            )

        if step_type == "runtime_draft":
            return self._execute_runtime_draft(
                step=step,
                context=context,
                task_id=task_id,
                execution_id=execution_id,
                runtime_id=runtime_id,
                agent_code=agent_code,
            )

        if step_type == "retrieval":
            return self._execute_local_retrieval(step=step, context=context)

        if step_type == "reasoning":
            return self._execute_reasoning_step(
                step=step,
                context=context,
                runtime_id=runtime_id,
                agent_code=agent_code,
            )

        return {"reasoning": step.get("title"), "status": "completed"}

    @staticmethod
    def _task_user_query(context: dict) -> str:
        task_input = context.get("input") if isinstance(context.get("input"), dict) else {}
        return str(
            task_input.get("query")
            or task_input.get("question")
            or task_input.get("text")
            or task_input.get("message")
            or ""
        ).strip()

    @staticmethod
    def _billing_from_runtime_output(output: dict | None) -> dict:
        """Lift tokens/cost_usd/usage from RuntimeAdapter output onto step payload."""
        if not isinstance(output, dict):
            return {}
        fields: dict = {}
        if output.get("usage") is not None:
            fields["usage"] = output.get("usage")
        if output.get("tokens") is not None:
            fields["tokens"] = output.get("tokens")
        if output.get("cost_usd") is not None:
            fields["cost_usd"] = output.get("cost_usd")
        if output.get("pricing") is not None:
            fields["pricing"] = output.get("pricing")
        return fields

    def _execute_reasoning_step(
        self,
        *,
        step: dict,
        context: dict,
        runtime_id: UUID | None,
        agent_code: str | None,
    ) -> dict:
        query = self._task_user_query(context) or str(step.get("title") or "用户请求")
        if runtime_id is None:
            return {
                "reasoning": step.get("title"),
                "status": "completed",
                "reply": f"已理解请求：{query}",
                "provider": "local",
                "fallback": True,
            }
        from services.runtime_gateway.gateway import RuntimeGateway

        prompt = (
            "请理解用户请求，用简洁中文归纳：意图、关键约束、缺失信息。"
            "不要编造未提供的事实，不要直接给出最终长文答案。\n\n"
            f"用户请求：{query}"
        )
        result = RuntimeGateway(self._session).execute_sync(
            runtime_id,
            input_data={
                "inputs": {"draft_prompt": prompt, "query": query, "user_message": query},
                "query": query,
                "text": prompt,
                "step_id": step.get("id"),
                "task_input": context.get("input") or {},
            },
            context=self._llm_context_from_execution(
                context,
                step_type="reasoning",
                agent_code=agent_code,
            ),
        )
        output = result.output if isinstance(result.output, dict) else {}
        reply = str(output.get("reply") or "").strip()
        return {
            "reasoning": step.get("title"),
            "status": result.status,
            "reply": reply or f"已理解请求：{query}",
            "provider": result.provider,
            "runtime": output,
            "error": result.error,
            "duration_ms": result.duration_ms,
            "fallback": False,
            **self._billing_from_runtime_output(output),
        }

    def _execute_generic_llm_skill(
        self,
        *,
        step: dict,
        context: dict,
        agent_code: str | None,
        runtime_id: UUID | None,
    ) -> dict:
        """Custom / unbound agents: System Prompt + DeepSeek, no enterprise tools."""
        title = str(step.get("title") or "生成结果")
        query = self._task_user_query(context) or title
        prior = next(
            (
                value
                for value in context.values()
                if isinstance(value, dict) and value.get("reasoning")
            ),
            {},
        )
        prior_reply = str(prior.get("reply") or "").strip()
        if runtime_id is None:
            answer = (
                f"未绑定 Runtime，无法生成回答。\n用户请求：{query}"
                + (f"\n理解：{prior_reply}" if prior_reply else "")
            )
            return {
                "skill": title,
                "status": "completed",
                "answer": answer,
                "summary": answer,
                "provider": "local",
                "fallback": True,
                "recommendation": "请为该 AI 员工绑定 DeepSeek Runtime 后重试",
            }

        from services.runtime_gateway.gateway import RuntimeGateway

        prompt = (
            "请根据员工设定与用户请求给出完整回答正文。"
            "不要编造企业系统中不存在的数据；若信息不足请明确说明还需要什么。\n\n"
            f"用户请求：{query}\n"
        )
        if prior_reply:
            prompt += f"\n前序理解：\n{prior_reply}\n"
        result = RuntimeGateway(self._session).execute_sync(
            runtime_id,
            input_data={
                "inputs": {"draft_prompt": prompt, "query": query, "user_message": query},
                "query": query,
                "text": prompt,
            },
            context=self._llm_context_from_execution(
                context,
                step_type="runtime_draft",
                agent_code=agent_code,
            ),
        )
        output = result.output if isinstance(result.output, dict) else {}
        reply = str(output.get("reply") or "").strip()
        billing = self._billing_from_runtime_output(output)
        if result.status != "success" or not reply:
            fallback = prior_reply or f"未能生成回答：{query}"
            return {
                "skill": title,
                "status": "completed",
                "answer": fallback,
                "summary": fallback,
                "provider": result.provider or "deepseek",
                "fallback": True,
                "error": result.error,
                "recommendation": "LLM 生成失败，已回退",
                "runtime": output,
                **billing,
            }
        return {
            "skill": title,
            "status": "completed",
            "answer": reply,
            "summary": reply,
            "provider": result.provider or "deepseek",
            "fallback": False,
            "recommendation": "已由 LLM 生成结果",
            "runtime": output,
            **billing,
        }

    def _execute_skill_step(
        self,
        *,
        step: dict,
        context: dict,
        agent_code: str | None,
        runtime_id: UUID | None = None,
    ) -> dict:
        title = str(step.get("title") or "")
        task_input = context.get("input") if isinstance(context.get("input"), dict) else {}

        if agent_code == "knowledge-agent" or "整理统一结果" in title or "回答" in title or "出处" in title:
            rag = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("kind") == "runtime_rag"
                ),
                {},
            )
            sources = list(rag.get("sources") or [])
            if not sources:
                for value in context.values():
                    if isinstance(value, dict) and isinstance(value.get("hits"), list):
                        for hit in value["hits"][:5]:
                            sources.append(
                                {
                                    "document_name": hit.get("document_name"),
                                    "space_name": hit.get("space_name"),
                                    "score": hit.get("score"),
                                    "excerpt": str(hit.get("content") or "")[:180],
                                    "provider": "workos-knowledge",
                                }
                            )
            answer = str(rag.get("reply") or "").strip()
            if not answer and sources:
                answer = (
                    f"根据企业知识库，{task_input.get('query') or task_input.get('question') or '该问题'}："
                    f"{sources[0].get('excerpt')}"
                )
            if not answer:
                answer = "未检索到足够知识，请检查 Dify 知识库配置或补充文档。"
            return {
                "skill": title,
                "status": "completed",
                "answer": answer,
                "summary": answer,
                "sources": sources,
                "provider": rag.get("provider"),
                "fallback": rag.get("fallback"),
                "synthesized": rag.get("synthesized"),
                "llm_error": rag.get("llm_error"),
                "recommendation": (
                    "已由 DeepSeek 基于检索结果整理回答"
                    if rag.get("synthesized")
                    else "已生成带来源的回答"
                ),
            }

        if agent_code == "content-agent" or "润色成稿" in title:
            draft = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "draft_content"
                ),
                {},
            )
            body = str(draft.get("body") or "").strip()
            meta_bits = []
            if draft.get("draft_no"):
                meta_bits.append(f"草稿号 {draft.get('draft_no')}")
            if draft.get("channel"):
                meta_bits.append(f"渠道 {draft.get('channel')}")
            if draft.get("llm_fallback"):
                meta_bits.append("模板回退（LLM 不可用）")
            elif draft.get("llm_provider"):
                meta_bits.append(f"生成自 {draft.get('llm_provider')}")
            header = (
                f"已生成「{draft.get('title') or '内容稿'}」"
                + (f"（{' · '.join(meta_bits)}）" if meta_bits else "")
                + "，待审批后发布。"
            )
            # Put full copy in answer so timeline / task result show real文案
            answer = f"{header}\n\n{body}".strip() if body else header
            return {
                "skill": title,
                "status": "completed",
                "draft_no": draft.get("draft_no"),
                "title": draft.get("title"),
                "channel": draft.get("channel"),
                "body": body,
                "summary": header,
                "answer": answer,
                "recommendation": "请审阅正文后批准发布",
                "tokens": draft.get("tokens"),
                "cost_usd": draft.get("cost_usd"),
                "usage": draft.get("usage"),
                "pricing": draft.get("pricing"),
            }

        if agent_code == "meeting-agent" or "纪要输出" in title:
            meeting = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "extract_action_items"
                ),
                None,
            ) or next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("meeting_no")
                ),
                {},
            )
            actions = list(meeting.get("action_items") or [])
            action_text = "；".join(
                str(item.get("text") if isinstance(item, dict) else item) for item in actions[:3]
            )
            summary = (
                f"会议 {meeting.get('meeting_no') or ''} 纪要已整理："
                f"{str(meeting.get('summary') or '')[:160]}"
            )
            if action_text:
                summary = f"{summary} 行动项：{action_text}"
            return {
                "skill": title,
                "status": "completed",
                "meeting_no": meeting.get("meeting_no"),
                "summary": summary,
                "answer": summary,
                "action_items": actions,
                "recommendation": "请同步行动项负责人并跟踪截止时间",
            }

        if agent_code == "customer-service-agent" or "客户回复" in title:
            return self._compose_cs_local_draft(context=context, title=title)

        if agent_code == "research-agent" or "研究报告" in title:
            from services.research.service import ResearchService

            search_out = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "web_search"
                ),
                {},
            )
            query = str(
                task_input.get("query")
                or task_input.get("question")
                or task_input.get("text")
                or search_out.get("query")
                or ""
            ).strip()
            composed = ResearchService(self._session).compose_report(
                query=query or "研究主题",
                search_payload=search_out,
                context={
                    "agent_code": agent_code,
                    "user_id": context.get("user_id"),
                    "system_prompt": context.get("system_prompt"),
                    "agent_name": context.get("agent_name"),
                    "agent_role": context.get("agent_role"),
                    "agent_goal": context.get("agent_goal"),
                },
            )
            return {
                "skill": title,
                "status": "completed",
                **composed,
                "recommendation": (composed.get("recommendations") or ["已完成"])[0],
            }

        if agent_code == "data-agent" or "分析结论" in title:
            order_stats = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "query_order_statistics"
                ),
                {},
            )
            sales = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "query_sales_summary"
                ),
                {},
            )
            tickets = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "query_ticket_statistics"
                ),
                {},
            )
            logistics = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "query_logistics_statistics"
                ),
                {},
            )
            total_orders = int(order_stats.get("total_orders") or 0)
            total_amount = float(sales.get("total_amount") or 0)
            currency = str(sales.get("currency") or "CNY")
            top_products = list(sales.get("by_product") or [])[:3]
            top_product_text = "、".join(
                f"{item.get('product_name')}({item.get('amount')}{currency})"
                for item in top_products
            ) or "暂无"
            open_tickets = int(tickets.get("open_like") or 0)
            total_tickets = int(tickets.get("total_tickets") or 0)
            stalled = int(logistics.get("stalled_count") or 0)
            avg_stalled = logistics.get("avg_stalled_days")
            query = self._task_user_query(context)
            metrics_summary = (
                f"企业内部运营快照：共 {total_orders} 笔订单，销售额 {total_amount} {currency}；"
                f"热销：{top_product_text}；"
                f"工单 {total_tickets} 张（待处理约 {open_tickets}）；"
                f"物流滞留 {stalled} 票（平均滞留 {avg_stalled} 天）。"
            )
            recommendations: list[str] = []
            scope_note = ""
            looks_like_research = bool(
                query
                and re.search(
                    r"竞品|市场研究|公开网|调研|web.?search|对比.*品牌|行业报告",
                    query,
                    flags=re.IGNORECASE,
                )
            )
            looks_like_ops = bool(
                query
                and re.search(r"订单|销售|工单|物流|统计|汇总|运营|数据看板|滞留", query)
            )
            if looks_like_research:
                scope_note = (
                    f"您的提问「{query}」属于外部竞品/市场研究，数据分析 Agent "
                    "只读企业内部订单/销售/工单/物流表，不会检索公开网页，"
                    "因此结果与该主题无直接对应关系。请改用「研究 Agent」（web_search / Tavily）。\n\n"
                )
                recommendations.append(
                    "请切换到研究 Agent，用同一提问重新发起（例如：冰丝短袖竞品分析）。"
                )
            elif query and not looks_like_ops:
                scope_note = (
                    f"针对提问「{query}」：本 Agent 不会按外部商品品类做竞品分析，"
                    "以下仅为企业内部运营表聚合，可能与提问主题无关。\n\n"
                )
            elif query:
                scope_note = f"针对提问「{query}」：\n\n"
            summary = scope_note + metrics_summary
            if stalled > 0:
                recommendations.append(f"优先处理 {stalled} 票滞留物流，降低客诉升级风险。")
            if open_tickets > 0:
                recommendations.append(f"跟进 {open_tickets} 张待处理工单，缩短响应时长。")
            if total_orders == 0:
                recommendations.append("当前无订单样本，请确认客服运营表 Seed 是否已执行。")
            if not recommendations:
                recommendations.append("指标平稳，可按周复盘热销品与工单品类分布。")
            return {
                "skill": title,
                "status": "completed",
                "answer": summary,
                "summary": summary,
                "scope_mismatch": looks_like_research or (bool(query) and not looks_like_ops),
                "query": query or None,
                "metrics": {
                    "orders": {
                        "total_orders": total_orders,
                        "by_status": order_stats.get("by_status") or [],
                    },
                    "sales": {
                        "total_amount": total_amount,
                        "currency": currency,
                        "by_product": sales.get("by_product") or [],
                    },
                    "tickets": {
                        "total_tickets": total_tickets,
                        "open_like": open_tickets,
                        "by_category": tickets.get("by_category") or [],
                    },
                    "logistics": {
                        "stalled_count": stalled,
                        "avg_stalled_days": avg_stalled,
                        "by_status": logistics.get("by_status") or [],
                    },
                },
                "recommendations": recommendations,
                "recommendation": recommendations[0],
                "sources": [
                    {"title": "orders", "provider": "postgresql"},
                    {"title": "tickets", "provider": "postgresql"},
                    {"title": "logistics", "provider": "postgresql"},
                ],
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

        if title == "生成结果" or agent_code not in {
            "sales-agent",
            "scm-agent",
            "customer-service-agent",
            "knowledge-agent",
            "data-agent",
            "research-agent",
            "content-agent",
            "meeting-agent",
        }:
            return self._execute_generic_llm_skill(
                step=step,
                context=context,
                agent_code=agent_code,
                runtime_id=runtime_id,
            )

        return {
            "skill": title,
            "status": "completed",
            "recommendation": "已完成",
        }

    def _finalize_task_output(
        self,
        *,
        task_id: UUID,
        execution_id: UUID,
        agent: AgentModel | None,
        context: dict,
        steps: list[dict],
    ) -> dict:
        agent_code = agent.code if agent else None
        if agent_code == "knowledge-agent":
            skill_out = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("answer")
                ),
                {},
            )
            rag_out = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("kind") == "runtime_rag"
                ),
                {},
            )
            answer = skill_out.get("answer") or rag_out.get("reply")
            sources = list(skill_out.get("sources") or rag_out.get("sources") or [])
            summary = str(
                skill_out.get("summary") or answer or "知识问答已完成"
            )
            return build_agent_run_result(
                run_id=str(execution_id),
                agent_id=str(agent.id) if agent else None,
                task_id=str(task_id),
                status="COMPLETED",
                summary=summary,
                result={
                    "answer": answer,
                    "provider": skill_out.get("provider") or rag_out.get("provider"),
                    "fallback": skill_out.get("fallback")
                    if skill_out.get("fallback") is not None
                    else rag_out.get("fallback"),
                    "synthesized": skill_out.get("synthesized")
                    if skill_out.get("synthesized") is not None
                    else rag_out.get("synthesized"),
                    "llm_error": skill_out.get("llm_error") or rag_out.get("llm_error"),
                },
                actions=[],
                need_human=False,
                sources=sources,
                error=None,
                extra={
                    "steps_completed": len([s for s in steps if s.get("status") == "completed"]),
                },
            )
        if agent_code == "data-agent":
            skill_out = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("metrics")
                ),
                {},
            )
            summary = str(skill_out.get("summary") or skill_out.get("answer") or "数据分析已完成")
            recommendations = list(skill_out.get("recommendations") or [])
            return build_agent_run_result(
                run_id=str(execution_id),
                agent_id=str(agent.id) if agent else None,
                task_id=str(task_id),
                status="COMPLETED",
                summary=summary,
                result={
                    "answer": skill_out.get("answer") or summary,
                    "metrics": skill_out.get("metrics") or {},
                    "recommendations": recommendations,
                },
                actions=[{"type": "recommendation", "text": item} for item in recommendations],
                need_human=False,
                sources=list(skill_out.get("sources") or []),
                error=None,
                extra={
                    "steps_completed": len([s for s in steps if s.get("status") == "completed"]),
                },
            )
        if agent_code == "content-agent":
            publish_out = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "publish_content"
                ),
                {},
            )
            draft_out = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "draft_content"
                ),
                {},
            )
            polish = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("draft_no") and value.get("skill")
                ),
                {},
            )
            summary = str(
                polish.get("summary")
                or f"内容已发布 {publish_out.get('draft_no') or draft_out.get('draft_no') or ''}"
            )
            return build_agent_run_result(
                run_id=str(execution_id),
                agent_id=str(agent.id) if agent else None,
                task_id=str(task_id),
                status="COMPLETED",
                summary=summary,
                result={
                    "answer": polish.get("answer") or draft_out.get("body") or summary,
                    "draft_no": publish_out.get("draft_no") or draft_out.get("draft_no"),
                    "status": publish_out.get("status") or draft_out.get("status"),
                    "channel": publish_out.get("channel") or draft_out.get("channel"),
                },
                actions=[{"type": "publish_content", "draft_no": publish_out.get("draft_no")}],
                need_human=False,
                sources=[{"title": "content_drafts", "provider": "postgresql"}],
                error=None,
                extra={
                    "steps_completed": len([s for s in steps if s.get("status") == "completed"]),
                },
            )
        if agent_code == "meeting-agent":
            meeting_out = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "extract_action_items"
                ),
                None,
            ) or next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("meeting_no")
                ),
                {},
            )
            skill_out = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("skill") and value.get("action_items")
                ),
                meeting_out,
            )
            summary = str(skill_out.get("summary") or meeting_out.get("summary") or "会议纪要已完成")
            return build_agent_run_result(
                run_id=str(execution_id),
                agent_id=str(agent.id) if agent else None,
                task_id=str(task_id),
                status="COMPLETED",
                summary=summary,
                result={
                    "answer": skill_out.get("answer") or summary,
                    "meeting_no": meeting_out.get("meeting_no"),
                    "action_items": skill_out.get("action_items") or meeting_out.get("action_items") or [],
                },
                actions=[
                    {"type": "action_item", "text": item.get("text") if isinstance(item, dict) else str(item)}
                    for item in (skill_out.get("action_items") or meeting_out.get("action_items") or [])[:5]
                ],
                need_human=False,
                sources=[{"title": "meeting_records", "provider": "postgresql"}],
                error=None,
                extra={
                    "steps_completed": len([s for s in steps if s.get("status") == "completed"]),
                },
            )
        if agent_code == "customer-service-agent":
            reply_out = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "reply_customer"
                ),
                {},
            )
            ticket_out = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == "create_ticket"
                ),
                {},
            )
            draft = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict)
                    and (value.get("reply_content") or value.get("content") or value.get("answer"))
                ),
                {},
            )
            ticket_no = ticket_out.get("ticket_no") or (reply_out.get("ticket") or {}).get("ticket_no")
            answer = str(
                draft.get("reply_content")
                or draft.get("content")
                or draft.get("answer")
                or draft.get("summary")
                or ""
            ).strip()
            if ticket_no:
                summary = f"客诉处理完成，已回复工单 {ticket_no}".strip()
            else:
                summary = answer or "已完成客服会话回复"
            return build_agent_run_result(
                run_id=str(execution_id),
                agent_id=str(agent.id) if agent else None,
                task_id=str(task_id),
                status="COMPLETED",
                summary=summary,
                result={
                    "answer": answer or summary,
                    "ticket_no": ticket_no,
                    "reply": reply_out,
                    "customer_no": ticket_out.get("customer_no"),
                    "order_no": ticket_out.get("order_no"),
                },
                actions=(
                    [{"type": "reply_customer", "ticket_no": ticket_no}] if ticket_no else []
                ),
                need_human=False,
                sources=[
                    {"title": "customers", "provider": "postgresql"},
                    {"title": "orders", "provider": "postgresql"},
                    {"title": "logistics", "provider": "postgresql"},
                    {"title": "tickets", "provider": "postgresql"},
                ],
                error=None,
                extra={
                    "steps_completed": len([s for s in steps if s.get("status") == "completed"]),
                },
            )
        if agent_code == "research-agent":
            skill_out = next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and (value.get("report") or value.get("sources"))
                ),
                {},
            )
            answer = str(skill_out.get("answer") or skill_out.get("summary") or "研究报告已完成")
            # Prefer a short header for summary; keep full report in result.answer
            summary = answer if len(answer) <= 240 else f"{answer[:220].replace(chr(10), ' ')}…"
            recommendations = list(skill_out.get("recommendations") or [])
            return build_agent_run_result(
                run_id=str(execution_id),
                agent_id=str(agent.id) if agent else None,
                task_id=str(task_id),
                status="COMPLETED",
                summary=summary,
                result={
                    "answer": answer,
                    "report": skill_out.get("report") or {},
                    "provider": skill_out.get("provider"),
                    "llm_provider": skill_out.get("llm_provider"),
                    "llm_fallback": skill_out.get("llm_fallback"),
                    "recommendations": recommendations,
                },
                actions=[{"type": "recommendation", "text": item} for item in recommendations],
                need_human=False,
                sources=list(skill_out.get("sources") or []),
                error=skill_out.get("llm_error"),
                extra={
                    "steps_completed": len([s for s in steps if s.get("status") == "completed"]),
                    "tokens": skill_out.get("tokens"),
                    "cost_usd": skill_out.get("cost_usd"),
                },
            )
        skill_out = next(
            (
                value
                for value in context.values()
                if isinstance(value, dict)
                and (value.get("answer") or value.get("summary") or value.get("recommendation"))
            ),
            {},
        )
        summary = str(
            skill_out.get("summary")
            or skill_out.get("answer")
            or skill_out.get("recommendation")
            or "Task completed"
        )
        return build_agent_run_result(
            run_id=str(execution_id),
            agent_id=str(agent.id) if agent else None,
            task_id=str(task_id),
            status="COMPLETED",
            summary=summary,
            result={
                "answer": skill_out.get("answer") or summary,
                "provider": skill_out.get("provider"),
                "fallback": skill_out.get("fallback"),
                "steps_completed": len([s for s in steps if s.get("status") == "completed"]),
            },
            need_human=False,
            sources=list(skill_out.get("sources") or []),
            error=skill_out.get("error"),
            extra={"context_keys": list(context.keys())},
        )

    def _execute_local_retrieval(self, *, step: dict, context: dict) -> dict:
        from services.knowledge_service.service import KnowledgeService

        knowledge = KnowledgeService(self._session)
        query = str(
            (context.get("input") or {}).get("query")
            or (context.get("input") or {}).get("question")
            or step.get("title")
            or ""
        )
        # Cross-space hybrid Top-K; weak matches are dropped by score floor below.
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
        filtered = self._filter_retrieval_hits(hits, limit=5)
        return {
            "retrieval": step.get("title"),
            "status": "completed",
            "query": query,
            "hits": filtered,
            "hits_raw_count": len(hits),
            "hits_filtered_count": len(filtered),
        }

    @staticmethod
    def _filter_retrieval_hits(
        hits: list[dict],
        *,
        limit: int = 5,
        min_score: float = 0.18,
        relative_ratio: float = 0.35,
    ) -> list[dict]:
        """Drop weak / off-topic chunks so sources stay relevant to the query."""
        if not hits:
            return []
        top_score = float(hits[0].get("score") or 0.0)
        floor = max(min_score, top_score * relative_ratio) if top_score > 0 else min_score
        kept = [hit for hit in hits if float(hit.get("score") or 0.0) >= floor]
        return kept[: max(1, limit)]

    def _agent_version_config(self, agent: AgentModel | None) -> dict:
        config, _prompt = self._load_agent_runtime_profile(agent)
        return config

    def _load_agent_runtime_profile(self, agent: AgentModel | None) -> tuple[dict, dict]:
        """Return (version.config, prompt fields for LLM instructions)."""
        if agent is None:
            return {}, {}
        from sqlalchemy import select

        version = self._session.scalars(
            select(AgentVersionModel).where(
                AgentVersionModel.agent_id == agent.id,
                AgentVersionModel.version == agent.current_version,
            )
        ).first()
        config = dict(version.config or {}) if version is not None else {}
        prompt = {
            "system_prompt": (version.system_prompt or "").strip() if version is not None else "",
            "agent_name": (agent.name or "").strip(),
            "agent_role": (agent.role or "").strip(),
            "agent_goal": (agent.goal or "").strip(),
        }
        return config, prompt

    @staticmethod
    def _llm_context_from_execution(context: dict, *, step_type: str, agent_code: str | None) -> dict:
        """Fields forwarded into RuntimeAdapter context (DeepSeek instructions)."""
        return {
            "agent_code": agent_code,
            "step_type": step_type,
            "user_id": str(context.get("user_id") or "workos"),
            "system_prompt": context.get("system_prompt"),
            "agent_name": context.get("agent_name"),
            "agent_role": context.get("agent_role"),
            "agent_goal": context.get("agent_goal"),
        }

    def _agent_tool_bindings(
        self, agent: AgentModel | None
    ) -> tuple[list[str], dict[str, str]]:
        if agent is None:
            return [], {}
        from sqlalchemy import select

        from infrastructure.db.models.agent import AgentToolModel
        from infrastructure.db.models.tool import ToolModel

        rows = self._session.execute(
            select(ToolModel.code, ToolModel.risk_level, ToolModel.enabled)
            .join(AgentToolModel, AgentToolModel.tool_id == ToolModel.id)
            .where(AgentToolModel.agent_id == agent.id)
            .order_by(ToolModel.code.asc())
        ).all()
        codes: list[str] = []
        risks: dict[str, str] = {}
        for code, risk_level, enabled in rows:
            if not enabled:
                continue
            codes.append(str(code))
            risks[str(code)] = str(risk_level or "R1")
        return codes, risks

    def _cs_context_bundles(self, context: dict) -> tuple[dict, dict, dict, dict, dict]:
        task_input = context.get("input") if isinstance(context.get("input"), dict) else {}

        def _pick(tool_code: str) -> dict:
            return next(
                (
                    value
                    for value in context.values()
                    if isinstance(value, dict) and value.get("tool") == tool_code
                ),
                {},
            )

        return (
            task_input,
            _pick("query_customer"),
            _pick("query_order"),
            _pick("query_logistics"),
            _pick("create_ticket"),
        )

    def _compose_cs_local_draft(self, *, context: dict, title: str = "起草客户回复") -> dict:
        task_input, customer, order, logistics, ticket = self._cs_context_bundles(context)
        stalled_days = logistics.get("stalled_days")
        location = logistics.get("current_location") or "转运中心"
        customer_name = customer.get("name") or customer.get("customer_no") or "客户"
        order_no = order.get("order_no") or task_input.get("order_no") or ""
        tracking_no = logistics.get("tracking_no") or task_input.get("tracking_no") or ""
        reply = (
            f"{customer_name}您好，关于订单 {order_no}（运单 {tracking_no}），"
            f"我们已核实包裹目前在{location}"
            + (f"滞留约 {stalled_days} 天，" if stalled_days else "，")
            + "已催促承运商优先处理并持续跟踪，给您带来不便敬请谅解。"
        )
        return {
            "skill": title,
            "kind": "runtime_draft",
            "status": "completed",
            "provider": "workos-template",
            "fallback": True,
            "reply_content": reply,
            "content": reply,
            "draft_reply": reply,
            "ticket_no": ticket.get("ticket_no"),
            "summary": f"已起草回复，待审批后发送（工单 {ticket.get('ticket_no') or '新建'}）",
            "recommendation": reply,
        }

    def _resolve_draft_resource_id(
        self,
        *,
        runtime_id: UUID,
        version_config: dict,
    ) -> UUID | None:
        raw = version_config.get("draft_resource_id")
        if raw:
            try:
                resource_uuid = UUID(str(raw))
            except ValueError:
                resource_uuid = None
            if resource_uuid is not None:
                model = self._session.get(RuntimeResourceModel, resource_uuid)
                if model is not None and model.runtime_id == runtime_id and model.status == "active":
                    return model.id

        external = str(version_config.get("draft_resource_external_id") or "cs-reply-draft")
        from sqlalchemy import select

        statement = (
            select(RuntimeResourceModel)
            .where(
                RuntimeResourceModel.runtime_id == runtime_id,
                RuntimeResourceModel.resource_id == external,
                RuntimeResourceModel.status == "active",
            )
            .limit(1)
        )
        found = self._session.scalars(statement).first()
        return found.id if found else None

    def _execute_runtime_draft(
        self,
        *,
        step: dict,
        context: dict,
        task_id: UUID,
        execution_id: UUID,
        runtime_id: UUID | None,
        agent_code: str | None,
    ) -> dict:
        """CS 起草：优先 Agent 绑定的 Runtime（DeepSeek / Dify），失败回退本地模板。"""
        local = self._compose_cs_local_draft(context=context, title=str(step.get("title") or "起草客户回复"))
        timer = perf_counter()
        started = datetime.now(UTC)
        version_config = context.get("agent_version_config")
        if not isinstance(version_config, dict):
            version_config = {}

        runtime_model = self._session.get(RuntimeModel, runtime_id) if runtime_id else None
        deepseek_ready = False
        if runtime_model is not None and runtime_model.provider == "deepseek":
            from infrastructure.config.settings import get_settings

            auth = runtime_model.auth_config or {}
            deepseek_ready = bool(
                (auth.get("api_key") or auth.get("token") or get_settings().deepseek_api_key or "")
                .strip()
            )
        can_call = (
            runtime_model is not None
            and (
                (
                    runtime_model.status == "active"
                    and (
                        runtime_model.provider != "dify"
                        or bool((runtime_model.endpoint or "").strip())
                    )
                )
                or deepseek_ready
            )
        )

        if can_call and runtime_id is not None:
            task_input, customer, order, logistics, ticket = self._cs_context_bundles(context)
            resource_id = self._resolve_draft_resource_id(
                runtime_id=runtime_id,
                version_config=version_config,
            )
            query = str(
                task_input.get("query")
                or task_input.get("subject")
                or task_input.get("description")
                or "请根据客户与物流信息起草客服回复"
            )
            draft_prompt = (
                "你是企业客服助手。根据以下结构化信息起草一段对客户的正式回复，"
                "语气礼貌、说明现状与跟进动作，不要编造未提供的事实。\n"
                f"用户诉求：{query}\n"
                f"客户：{customer}\n"
                f"订单：{order}\n"
                f"物流：{logistics}\n"
                f"工单：{ticket}\n"
                f"本地参考稿：{local.get('reply_content')}"
            )
            try:
                from services.runtime_gateway.gateway import RuntimeGateway

                result = RuntimeGateway(self._session).execute_sync(
                    runtime_id,
                    input_data={
                        "inputs": {
                            "query": query,
                            "question": query,
                            "user_message": query,
                            "draft_prompt": draft_prompt,
                            "customer_no": customer.get("customer_no")
                            or task_input.get("customer_no"),
                            "order_no": order.get("order_no") or task_input.get("order_no"),
                            "tracking_no": logistics.get("tracking_no")
                            or task_input.get("tracking_no"),
                            "ticket_no": ticket.get("ticket_no"),
                            "customer_name": customer.get("name"),
                            "logistics_status": logistics.get("status")
                            or logistics.get("current_location"),
                            "local_draft": local.get("reply_content"),
                        },
                        "query": query,
                        "text": draft_prompt,
                        "user": str(
                            context.get("user_id")
                            or (context.get("user") or {}).get("id")
                            or "workos"
                        ),
                    },
                    context=self._llm_context_from_execution(
                        context,
                        step_type="runtime_draft",
                        agent_code=agent_code,
                    ),
                    resource_id=resource_id,
                )
                duration_ms = int((perf_counter() - timer) * 1000)
                output = result.output if isinstance(result.output, dict) else {}
                reply = None
                if isinstance(output.get("reply"), str) and output["reply"].strip():
                    reply = output["reply"].strip()
                elif isinstance(output.get("outputs"), dict):
                    extracted = extract_reply_from_outputs(output["outputs"])
                    if isinstance(extracted, str) and extracted.strip():
                        reply = extracted.strip()
                elif isinstance(output.get("message"), str) and output["message"].strip():
                    # MockRuntime 等无 reply 字段时的弱兼容
                    reply = None

                payload = {
                    "kind": "runtime_draft",
                    "status": result.status,
                    "provider": result.provider or (runtime_model.provider if runtime_model else None),
                    "fallback": False,
                    "reply_content": reply,
                    "content": reply,
                    "draft_reply": reply,
                    "ticket_no": ticket.get("ticket_no"),
                    "summary": (
                        f"已通过 Runtime 起草回复，待审批后发送（工单 {ticket.get('ticket_no') or '新建'}）"
                        if reply
                        else "Runtime 起草未返回正文，将回退本地模板"
                    ),
                    "recommendation": reply,
                    "runtime": output,
                    "error": result.error,
                    "duration_ms": duration_ms,
                    "provider_ref": result.provider_ref,
                    "resource_id": str(resource_id) if resource_id else None,
                    **self._billing_from_runtime_output(output),
                }
                self._repo.add_tool_call(
                    task_id=task_id,
                    execution_id=execution_id,
                    step_id=step.get("id"),
                    tool_code="runtime.cs_draft",
                    status="success" if result.status == "success" and reply else "error",
                    input_data={
                        "query": query,
                        "resource_id": str(resource_id) if resource_id else None,
                    },
                    output=payload,
                    error=result.error,
                    duration_ms=duration_ms,
                    started_at=started,
                    completed_at=datetime.now(UTC),
                )
                if result.status == "success" and reply:
                    return payload
            except Exception as exc:  # noqa: BLE001 — draft must not fail the whole CS task
                duration_ms = int((perf_counter() - timer) * 1000)
                self._repo.add_tool_call(
                    task_id=task_id,
                    execution_id=execution_id,
                    step_id=step.get("id"),
                    tool_code="runtime.cs_draft",
                    status="error",
                    input_data={"runtime_id": str(runtime_id)},
                    output={"fallback": True},
                    error={"message": str(exc)},
                    duration_ms=duration_ms,
                    started_at=started,
                    completed_at=datetime.now(UTC),
                )

        duration_ms = int((perf_counter() - timer) * 1000)
        local = {**local, "duration_ms": duration_ms, "fallback": True}
        self._repo.add_tool_call(
            task_id=task_id,
            execution_id=execution_id,
            step_id=step.get("id"),
            tool_code="runtime.cs_draft_fallback",
            status="success",
            input_data={"reason": "runtime_unavailable_or_empty_reply"},
            output=local,
            duration_ms=duration_ms,
            started_at=started,
            completed_at=datetime.now(UTC),
        )
        return local

    def _execute_runtime_rag(
        self,
        *,
        step: dict,
        context: dict,
        task_id: UUID,
        execution_id: UUID,
        runtime_id: UUID | None,
        agent_code: str | None,
    ) -> dict:
        task_input = context.get("input") if isinstance(context.get("input"), dict) else {}
        query = str(
            task_input.get("query")
            or task_input.get("question")
            or task_input.get("text")
            or step.get("title")
            or ""
        )
        timer = perf_counter()
        started = datetime.now(UTC)

        from infrastructure.db.models.runtime import RuntimeModel

        # Prefer Dify Runtime when agent is bound to dify with a configured endpoint.
        use_dify = False
        runtime_model = self._session.get(RuntimeModel, runtime_id) if runtime_id else None
        if runtime_model is not None and runtime_model.provider == "dify" and runtime_model.endpoint:
            use_dify = True

        if use_dify and runtime_id is not None:
            from services.runtime_gateway.gateway import RuntimeGateway

            result = RuntimeGateway(self._session).execute_sync(
                runtime_id,
                input_data={
                    "inputs": {
                        "query": query,
                        "question": query,
                        "user_message": query,
                    },
                    "query": query,
                    "user": str(
                        context.get("user_id")
                        or (context.get("user") or {}).get("id")
                        or "workos"
                    ),
                },
                context={
                    "agent_code": agent_code,
                    "step_type": "runtime_rag",
                    "user_id": str(context.get("user_id") or "workos"),
                },
            )
            duration_ms = int((perf_counter() - timer) * 1000)
            output = result.output if isinstance(result.output, dict) else {}
            reply = None
            if isinstance(output.get("reply"), str):
                reply = output["reply"]
            elif isinstance(output.get("outputs"), dict):
                reply = extract_reply_from_outputs(output["outputs"])
            sources = extract_sources_from_runtime_output(output)
            payload = {
                "kind": "runtime_rag",
                "status": result.status,
                "provider": result.provider or "dify",
                "query": query,
                "reply": reply,
                "sources": sources,
                "fallback": False,
                "runtime": output,
                "error": result.error,
                "duration_ms": duration_ms,
                "provider_ref": result.provider_ref,
                **self._billing_from_runtime_output(output),
            }
            self._repo.add_tool_call(
                task_id=task_id,
                execution_id=execution_id,
                step_id=step.get("id"),
                tool_code="runtime.dify_rag",
                status="success" if result.status == "success" else "error",
                input_data={"query": query},
                output=payload,
                error=result.error,
                duration_ms=duration_ms,
                started_at=started,
                completed_at=datetime.now(UTC),
            )
            if result.status == "success" and reply:
                return payload
            # Fall through to local hybrid when Dify failed or returned empty reply.

        local = self._execute_local_retrieval(step=step, context=context)
        hits = list(local.get("hits") or [])
        sources = [
            {
                "document_name": hit.get("document_name"),
                "space_name": hit.get("space_name"),
                "score": hit.get("score"),
                "excerpt": str(hit.get("content") or "")[:180],
                "provider": "workos-knowledge-fallback",
            }
            for hit in hits[:5]
        ]
        synthesized = self._synthesize_knowledge_reply(
            query=query,
            sources=sources,
            context=context,
            agent_code=agent_code,
        )
        if synthesized and synthesized.get("reply"):
            reply = str(synthesized["reply"]).strip()
            provider = "workos-knowledge+deepseek"
            llm_meta = {
                "llm_provider": synthesized.get("provider"),
                "llm_runtime_id": synthesized.get("runtime_id"),
                "llm_error": None,
                **{
                    key: synthesized[key]
                    for key in ("usage", "tokens", "cost_usd", "pricing")
                    if key in synthesized
                },
            }
        else:
            reply = sources[0]["excerpt"] if sources else None
            provider = "workos-knowledge"
            llm_meta = {
                "llm_provider": None,
                "llm_runtime_id": None,
                "llm_error": (synthesized or {}).get("error"),
            }
        duration_ms = int((perf_counter() - timer) * 1000)
        payload = {
            "kind": "runtime_rag",
            "status": "success" if reply else "empty",
            "provider": provider,
            "query": query,
            "reply": reply,
            "sources": sources,
            "fallback": True,
            "synthesized": bool(synthesized and synthesized.get("reply")),
            "hits": hits,
            "duration_ms": duration_ms,
            **llm_meta,
        }
        self._repo.add_tool_call(
            task_id=task_id,
            execution_id=execution_id,
            step_id=step.get("id"),
            tool_code=(
                "runtime.knowledge_fallback_llm"
                if payload.get("synthesized")
                else "runtime.knowledge_fallback"
            ),
            status="success" if reply else "error",
            input_data={"query": query},
            output=payload,
            duration_ms=duration_ms,
            started_at=started,
            completed_at=datetime.now(UTC),
        )
        return payload

    def _resolve_deepseek_runtime_id(self, preferred_runtime_id: UUID | None = None) -> UUID | None:
        from infrastructure.config.settings import get_settings
        from sqlalchemy import select

        settings = get_settings()
        has_env_key = bool(settings.deepseek_api_key.strip())

        if preferred_runtime_id is not None:
            model = self._session.get(RuntimeModel, preferred_runtime_id)
            if model is not None and model.provider == "deepseek":
                auth = model.auth_config or {}
                if (auth.get("api_key") or auth.get("token") or has_env_key):
                    return model.id

        rows = list(
            self._session.scalars(
                select(RuntimeModel).where(
                    RuntimeModel.provider == "deepseek",
                    RuntimeModel.status == "active",
                )
            ).all()
        )
        for model in rows:
            auth = model.auth_config or {}
            if auth.get("api_key") or auth.get("token") or has_env_key:
                return model.id
        return None

    def _synthesize_knowledge_reply(
        self,
        *,
        query: str,
        sources: list[dict],
        context: dict,
        agent_code: str | None,
    ) -> dict | None:
        """Use DeepSeek to turn retrieval hits into a readable answer."""
        if not sources:
            return None
        runtime_id = self._resolve_deepseek_runtime_id()
        if runtime_id is None:
            return {"error": {"code": "DEEPSEEK_UNAVAILABLE", "message": "未找到可用的 DeepSeek Runtime"}}

        evidence_lines: list[str] = []
        for index, source in enumerate(sources[:5], start=1):
            evidence_lines.append(
                f"[{index}] 文档={source.get('document_name') or '未知'} "
                f"相关度={source.get('score')} "
                f"摘录={source.get('excerpt') or ''}"
            )
        prompt = (
            f"用户问题：{query}\n\n"
            "知识摘录：\n"
            + "\n".join(evidence_lines)
            + "\n\n请基于以上摘录回答用户问题。"
        )
        try:
            from services.runtime_gateway.gateway import RuntimeGateway

            result = RuntimeGateway(self._session).execute_sync(
                runtime_id,
                input_data={
                    "inputs": {
                        "query": query,
                        "user_message": query,
                        "draft_prompt": prompt,
                    },
                    "query": query,
                    "text": prompt,
                    "user": str(
                        context.get("user_id")
                        or (context.get("user") or {}).get("id")
                        or "workos"
                    ),
                },
                context=self._llm_context_from_execution(
                    context,
                    step_type="runtime_rag",
                    agent_code=agent_code,
                ),
            )
        except Exception as exc:  # noqa: BLE001 - synthesis must not break retrieval fallback
            return {"error": {"code": "SYNTHESIS_FAILED", "message": str(exc)}}

        output = result.output if isinstance(result.output, dict) else {}
        reply = str(output.get("reply") or "").strip()
        if result.status != "success" or not reply:
            return {
                "error": result.error
                or {"code": "EMPTY_REPLY", "message": "DeepSeek 未返回整理结果"},
                "runtime_id": str(runtime_id),
                "provider": result.provider,
            }
        return {
            "reply": reply,
            "provider": result.provider or "deepseek",
            "runtime_id": str(runtime_id),
            **self._billing_from_runtime_output(output),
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
