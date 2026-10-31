from services.planner.plan_builder import build_execution_plan, plan_to_dict


def test_sales_inquiry_plan_has_send_step() -> None:
    plan = build_execution_plan(
        task_id="task_1",
        agent_code="sales-agent",
        input_data={"query": "ACME 500 X100 询盘"},
    )
    assert len(plan.steps) == 7
    assert plan.steps[-1].tool_code == "CRM.sendMessage"
    assert plan.steps[-1].risk_level == "R4"
    payload = plan_to_dict(plan)
    assert payload["steps"][-1]["toolCode"] == "CRM.sendMessage"


def test_scm_plan_uses_erp_and_oa() -> None:
    plan = build_execution_plan(
        task_id="task_scm",
        agent_code="scm-agent",
        input_data={"supplier": "Supplier A", "delay_days": 7},
    )
    assert len(plan.steps) == 4
    assert plan.steps[0].tool_code == "ERP.getOrders"
    assert plan.steps[-1].tool_code == "OA.notify"


def test_knowledge_plan_has_runtime_rag() -> None:
    plan = build_execution_plan(
        task_id="task_kb",
        agent_code="knowledge-agent",
        input_data={"query": "X100 售后政策是什么？"},
    )
    assert [step.type for step in plan.steps] == ["runtime_rag", "skill"]
