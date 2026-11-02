from domain.agent.catalog import (
    is_agent_visible,
    is_demo_listed,
)
from domain.agent.result_protocol import build_agent_run_result
from services.planner.plan_builder import build_execution_plan


def test_visible_agents_exclude_sales_scm_and_shells() -> None:
    assert is_agent_visible("knowledge-agent") is True
    assert is_agent_visible("customer-service-agent") is True
    assert is_agent_visible("data-agent") is True
    assert is_agent_visible("research-agent") is True
    assert is_agent_visible("content-agent") is True
    assert is_agent_visible("meeting-agent") is True
    assert is_agent_visible("sales-agent") is False
    assert is_agent_visible("scm-agent") is False
    assert is_agent_visible("hr-agent") is False
    assert is_agent_visible("finance-agent") is False
    assert is_agent_visible("custom-ops-helper") is True


def test_demo_list_hides_inquiry_and_scm() -> None:
    assert is_demo_listed("knowledge-qa") is True
    assert is_demo_listed("ops-analytics") is True
    assert is_demo_listed("competitor-research") is True
    assert is_demo_listed("cs-complaint") is True
    assert is_demo_listed("content-draft") is True
    assert is_demo_listed("meeting-minutes") is True
    assert is_demo_listed("inquiry") is False
    assert is_demo_listed("supplier-risk") is False


def test_knowledge_plan_uses_runtime_rag() -> None:
    plan = build_execution_plan(
        task_id="t1",
        agent_code="knowledge-agent",
        input_data={"query": "X100 售后政策是什么？"},
    )
    assert [step.type for step in plan.steps] == ["runtime_rag", "skill"]
    assert plan.steps[0].risk_level == "R1"
    assert plan.steps[1].risk_level == "R2"


def test_data_plan_r1_r2_only() -> None:
    plan = build_execution_plan(
        task_id="t2",
        agent_code="data-agent",
        input_data={"query": "销售额汇总"},
    )
    assert len(plan.steps) == 5
    assert {step.risk_level for step in plan.steps} <= {"R1", "R2"}


def test_agent_run_result_protocol_shape() -> None:
    payload = build_agent_run_result(
        run_id="exec_1",
        agent_id="agent_1",
        task_id="task_1",
        status="COMPLETED",
        summary="根据知识库……",
        result={"answer": "……"},
        sources=[{"document_name": "X100 售后政策"}],
    )
    assert payload["need_human"] is False
    assert payload["error"] is None
    assert payload["sources"][0]["document_name"] == "X100 售后政策"
