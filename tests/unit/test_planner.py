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
