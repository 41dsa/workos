from __future__ import annotations

from typing import Any
from uuid import uuid4

from domain.task.entities import ExecutionPlan, PlanStep

# Default CS pipeline order. Only bound tools are included at runtime.
CS_DEFAULT_PIPELINE: list[tuple[str, str, str]] = [
    ("query_customer", "查询客户", "R1"),
    ("query_order", "查询订单", "R1"),
    ("query_logistics", "查询物流", "R1"),
    ("create_ticket", "创建客服工单", "R3"),
    ("reply_customer", "回复客户", "R4"),
]


def build_execution_plan(
    *,
    task_id: str,
    agent_code: str | None,
    input_data: dict | None,
    bound_tool_codes: list[str] | None = None,
    version_config: dict | None = None,
    tool_risk_levels: dict[str, str] | None = None,
) -> ExecutionPlan:
    """Build a deterministic plan. CS agent respects bindings + version_config."""
    input_data = input_data or {}
    version_config = version_config or {}
    tool_risk_levels = tool_risk_levels or {}
    plan_id = f"plan_{uuid4().hex[:12]}"
    bound = {code for code in (bound_tool_codes or []) if code}

    if agent_code == "sales-agent" or (agent_code is None and _looks_like_inquiry(input_data)):
        steps = _sales_steps()
    elif agent_code == "scm-agent":
        steps = _scm_steps()
    elif agent_code == "customer-service-agent":
        steps = build_customer_service_steps(
            bound_tool_codes=bound if bound_tool_codes is not None else None,
            version_config=version_config,
            tool_risk_levels=tool_risk_levels,
        )
    elif agent_code == "knowledge-agent":
        steps = _knowledge_steps()
    elif agent_code == "data-agent":
        steps = _data_steps()
    elif agent_code == "research-agent":
        steps = _research_steps()
    elif agent_code == "content-agent":
        steps = _content_steps()
    elif agent_code == "meeting-agent":
        steps = _meeting_steps()
    else:
        steps = [
            PlanStep(id="step_1", title="理解请求", type="reasoning", risk_level="R0"),
            PlanStep(
                id="step_2",
                title="生成结果",
                type="skill",
                dependencies=["step_1"],
                risk_level="R2",
            ),
        ]

    return ExecutionPlan(id=plan_id, task_id=task_id, steps=steps, status="draft")


def build_customer_service_steps(
    *,
    bound_tool_codes: set[str] | None,
    version_config: dict[str, Any],
    tool_risk_levels: dict[str, str] | None = None,
) -> list[PlanStep]:
    """CS plan from version_config.plan_steps or bound tools (bindings drive execution)."""
    tool_risk_levels = tool_risk_levels or {}
    explicit = version_config.get("plan_steps")
    if isinstance(explicit, list) and explicit:
        return _steps_from_explicit(
            explicit,
            bound_tool_codes=bound_tool_codes if bound_tool_codes is not None else set(),
            tool_risk_levels=tool_risk_levels,
            version_config=version_config,
        )

    # None → default full catalog (unit tests). Empty set → honor unbound-all.
    if bound_tool_codes is None:
        effective_bound = {code for code, _, _ in CS_DEFAULT_PIPELINE}
    else:
        effective_bound = bound_tool_codes

    enable_draft = bool(version_config.get("enable_runtime_draft", True))
    steps: list[PlanStep] = []
    previous_id: str | None = None
    known_set = {code for code, _, _ in CS_DEFAULT_PIPELINE}

    def _append_tool(code: str, title: str, risk: str) -> None:
        nonlocal previous_id
        step_id = f"step_{len(steps) + 1}"
        steps.append(
            PlanStep(
                id=step_id,
                title=title,
                type="tool",
                dependencies=[previous_id] if previous_id else [],
                tool_code=code,
                risk_level=tool_risk_levels.get(code) or risk,
            )
        )
        previous_id = step_id

    for code, title, risk in CS_DEFAULT_PIPELINE:
        if code == "reply_customer":
            continue
        if code not in effective_bound:
            continue
        _append_tool(code, title, risk)

    extras = sorted(
        code for code in effective_bound if code not in known_set and code != "reply_customer"
    )
    for code in extras:
        _append_tool(code, code, tool_risk_levels.get(code) or "R2")

    if enable_draft and effective_bound:
        step_id = f"step_{len(steps) + 1}"
        steps.append(
            PlanStep(
                id=step_id,
                title="起草客户回复",
                type="runtime_draft",
                dependencies=[previous_id] if previous_id else [],
                risk_level="R2",
            )
        )
        previous_id = step_id

    if "reply_customer" in effective_bound:
        _append_tool("reply_customer", "回复客户", "R4")

    if not steps:
        steps = [
            PlanStep(
                id="step_1",
                title="未绑定任何 Tool，请在配置中勾选后保存发布",
                type="skill",
                risk_level="R0",
            )
        ]
    return steps


def preview_customer_service_plan(
    *,
    bound_tool_codes: list[str] | None,
    version_config: dict[str, Any] | None = None,
    tool_risk_levels: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """UI helper: serialize CS steps without creating a task."""
    steps = build_customer_service_steps(
        bound_tool_codes=set(bound_tool_codes) if bound_tool_codes is not None else None,
        version_config=version_config or {},
        tool_risk_levels=tool_risk_levels,
    )
    return [
        {
            "id": step.id,
            "title": step.title,
            "type": step.type,
            "tool_code": step.tool_code,
            "risk_level": step.risk_level,
            "dependencies": step.dependencies,
        }
        for step in steps
    ]


def plan_to_dict(plan: ExecutionPlan) -> dict:
    return {
        "id": plan.id,
        "taskId": plan.task_id,
        "status": plan.status,
        "steps": [
            {
                "id": step.id,
                "title": step.title,
                "type": step.type,
                "dependencies": step.dependencies,
                "status": step.status,
                "input": step.input,
                "output": step.output,
                "riskLevel": step.risk_level,
                "toolCode": step.tool_code,
            }
            for step in plan.steps
        ],
    }


def _steps_from_explicit(
    explicit: list[Any],
    *,
    bound_tool_codes: set[str],
    tool_risk_levels: dict[str, str],
    version_config: dict[str, Any],
) -> list[PlanStep]:
    steps: list[PlanStep] = []
    previous_id: str | None = None
    # Empty bound set means "do not filter" only when using explicit plan from UI that already chose tools
    filter_tools = bool(bound_tool_codes)

    for index, raw in enumerate(explicit):
        if not isinstance(raw, dict):
            continue
        step_type = str(raw.get("type") or "tool")
        tool_code = raw.get("tool_code") or raw.get("toolCode")
        if step_type == "tool":
            if not tool_code:
                continue
            tool_code = str(tool_code)
            if filter_tools and tool_code not in bound_tool_codes:
                continue
        if step_type == "runtime_draft" and not bool(
            version_config.get("enable_runtime_draft", True)
        ):
            continue

        step_id = str(raw.get("id") or f"step_{index + 1}")
        deps = raw.get("dependencies")
        if not isinstance(deps, list):
            deps = [previous_id] if previous_id else []
        deps = [str(item) for item in deps if item]

        title = str(raw.get("title") or tool_code or step_type)
        risk = str(
            raw.get("risk_level")
            or raw.get("riskLevel")
            or (tool_risk_levels.get(str(tool_code)) if tool_code else None)
            or "R2"
        )
        steps.append(
            PlanStep(
                id=step_id,
                title=title,
                type=step_type,
                dependencies=deps,
                tool_code=str(tool_code) if tool_code else None,
                risk_level=risk,
            )
        )
        previous_id = step_id

    if not steps:
        return [
            PlanStep(
                id="step_1",
                title="未配置可执行步骤",
                type="skill",
                risk_level="R0",
            )
        ]
    return steps


def _sales_steps() -> list[PlanStep]:
    return [
        PlanStep(id="step_1", title="查询客户", type="tool", tool_code="CRM.getCustomer", risk_level="R1"),
        PlanStep(
            id="step_2",
            title="查询产品",
            type="tool",
            dependencies=["step_1"],
            tool_code="ERP.getProduct",
            risk_level="R1",
        ),
        PlanStep(
            id="step_3",
            title="查询库存",
            type="tool",
            dependencies=["step_2"],
            tool_code="ERP.getInventory",
            risk_level="R1",
        ),
        PlanStep(
            id="step_4",
            title="查询价格",
            type="tool",
            dependencies=["step_3"],
            tool_code="ERP.getPrice",
            risk_level="R2",
        ),
        PlanStep(
            id="step_5",
            title="生成报价",
            type="skill",
            dependencies=["step_4"],
            risk_level="R2",
        ),
        PlanStep(
            id="step_6",
            title="创建CRM商机",
            type="tool",
            dependencies=["step_5"],
            tool_code="CRM.createOpportunity",
            risk_level="R3",
        ),
        PlanStep(
            id="step_7",
            title="发送客户",
            type="tool",
            dependencies=["step_6"],
            tool_code="CRM.sendMessage",
            risk_level="R4",
        ),
    ]


def _scm_steps() -> list[PlanStep]:
    return [
        PlanStep(
            id="step_1",
            title="查询供应商相关订单",
            type="tool",
            tool_code="ERP.getOrders",
            risk_level="R1",
        ),
        PlanStep(
            id="step_2",
            title="查询库存",
            type="tool",
            dependencies=["step_1"],
            tool_code="ERP.getInventory",
            risk_level="R1",
        ),
        PlanStep(
            id="step_3",
            title="风险研判",
            type="skill",
            dependencies=["step_2"],
            risk_level="R3",
        ),
        PlanStep(
            id="step_4",
            title="通知采购",
            type="tool",
            dependencies=["step_3"],
            tool_code="OA.notify",
            risk_level="R2",
        ),
    ]


def _knowledge_steps() -> list[PlanStep]:
    return [
        PlanStep(
            id="step_1",
            title="Dify RAG 检索与生成",
            type="runtime_rag",
            risk_level="R1",
        ),
        PlanStep(
            id="step_2",
            title="整理统一结果与来源",
            type="skill",
            dependencies=["step_1"],
            risk_level="R2",
        ),
    ]


def _data_steps() -> list[PlanStep]:
    return [
        PlanStep(
            id="step_1",
            title="统计订单",
            type="tool",
            tool_code="query_order_statistics",
            risk_level="R1",
        ),
        PlanStep(
            id="step_2",
            title="汇总销售",
            type="tool",
            dependencies=["step_1"],
            tool_code="query_sales_summary",
            risk_level="R1",
        ),
        PlanStep(
            id="step_3",
            title="统计工单",
            type="tool",
            dependencies=["step_2"],
            tool_code="query_ticket_statistics",
            risk_level="R1",
        ),
        PlanStep(
            id="step_4",
            title="统计物流",
            type="tool",
            dependencies=["step_3"],
            tool_code="query_logistics_statistics",
            risk_level="R1",
        ),
        PlanStep(
            id="step_5",
            title="生成分析结论与建议",
            type="skill",
            dependencies=["step_4"],
            risk_level="R2",
        ),
    ]


def _research_steps() -> list[PlanStep]:
    return [
        PlanStep(
            id="step_1",
            title="公开网页检索",
            type="tool",
            tool_code="web_search",
            risk_level="R1",
        ),
        PlanStep(
            id="step_2",
            title="整理研究报告与来源",
            type="skill",
            dependencies=["step_1"],
            risk_level="R2",
        ),
    ]


def _content_steps() -> list[PlanStep]:
    return [
        PlanStep(
            id="step_1",
            title="生成内容草稿",
            type="tool",
            tool_code="draft_content",
            risk_level="R2",
        ),
        PlanStep(
            id="step_2",
            title="润色成稿摘要",
            type="skill",
            dependencies=["step_1"],
            risk_level="R2",
        ),
        PlanStep(
            id="step_3",
            title="发布内容",
            type="tool",
            dependencies=["step_2"],
            tool_code="publish_content",
            risk_level="R4",
        ),
    ]


def _meeting_steps() -> list[PlanStep]:
    return [
        PlanStep(
            id="step_1",
            title="生成会议纪要",
            type="tool",
            tool_code="summarize_meeting",
            risk_level="R2",
        ),
        PlanStep(
            id="step_2",
            title="提取行动项",
            type="tool",
            dependencies=["step_1"],
            tool_code="extract_action_items",
            risk_level="R1",
        ),
        PlanStep(
            id="step_3",
            title="整理纪要输出",
            type="skill",
            dependencies=["step_2"],
            risk_level="R2",
        ),
    ]


def _looks_like_inquiry(input_data: dict) -> bool:
    text = str(input_data.get("query") or input_data.get("text") or "").lower()
    return "询盘" in text or "acme" in text or "x100" in text
