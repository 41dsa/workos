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


def test_data_agent_plan_uses_stats_tools() -> None:
    plan = build_execution_plan(
        task_id="task_data",
        agent_code="data-agent",
        input_data={"query": "统计订单与物流滞留"},
    )
    assert [step.type for step in plan.steps] == ["tool", "tool", "tool", "tool", "skill"]
    assert plan.steps[0].tool_code == "query_order_statistics"
    assert plan.steps[1].tool_code == "query_sales_summary"
    assert plan.steps[3].tool_code == "query_logistics_statistics"
    assert all(step.risk_level in {"R1", "R2"} for step in plan.steps)


def test_cs_agent_plan_ends_with_r4_reply() -> None:
    plan = build_execution_plan(
        task_id="task_cs",
        agent_code="customer-service-agent",
        input_data={
            "customer_no": "CUS10001",
            "order_no": "SO20261030001",
            "tracking_no": "SF123456789",
        },
    )
    assert [step.tool_code for step in plan.steps if step.type == "tool"] == [
        "query_customer",
        "query_order",
        "query_logistics",
        "create_ticket",
        "reply_customer",
    ]
    assert plan.steps[-1].risk_level == "R4"
    assert plan.steps[-2].type == "runtime_draft"
    assert plan.steps[-2].title == "起草客户回复"


def test_cs_agent_plan_follows_bound_tools() -> None:
    plan = build_execution_plan(
        task_id="task_cs_partial",
        agent_code="customer-service-agent",
        input_data={"customer_no": "CUS10001"},
        bound_tool_codes=["query_customer", "create_ticket", "reply_customer"],
        version_config={"enable_runtime_draft": True},
    )
    assert [step.tool_code for step in plan.steps if step.type == "tool"] == [
        "query_customer",
        "create_ticket",
        "reply_customer",
    ]
    assert any(step.type == "runtime_draft" for step in plan.steps)


def test_cs_agent_plan_can_disable_draft() -> None:
    plan = build_execution_plan(
        task_id="task_cs_nodraft",
        agent_code="customer-service-agent",
        input_data={"order_no": "SO20261030001"},
        bound_tool_codes=["query_order"],
        version_config={"enable_runtime_draft": False},
    )
    assert [step.type for step in plan.steps] == ["tool"]
    assert plan.steps[0].tool_code == "query_order"


def test_cs_agent_plan_without_params_is_conversational() -> None:
    plan = build_execution_plan(
        task_id="task_cs_chat",
        agent_code="customer-service-agent",
        input_data={"query": "你好，介绍下你自己"},
        bound_tool_codes=[
            "query_customer",
            "query_order",
            "create_ticket",
            "reply_customer",
        ],
        version_config={"enable_runtime_draft": True},
    )
    assert [step.type for step in plan.steps] == ["reasoning", "runtime_draft"]
    assert not any(step.type == "tool" for step in plan.steps)


def test_research_agent_plan_uses_web_search() -> None:
    plan = build_execution_plan(
        task_id="task_research",
        agent_code="research-agent",
        input_data={"query": "竞品市场"},
    )
    assert [step.type for step in plan.steps] == ["tool", "skill"]
    assert plan.steps[0].tool_code == "web_search"


def test_content_agent_plan_publish_r4() -> None:
    plan = build_execution_plan(
        task_id="task_content",
        agent_code="content-agent",
        input_data={"brief": "写一篇种草文案"},
    )
    assert [step.tool_code for step in plan.steps if step.type == "tool"] == [
        "draft_content",
        "publish_content",
    ]
    assert plan.steps[-1].risk_level == "R4"


def test_meeting_agent_plan() -> None:
    plan = build_execution_plan(
        task_id="task_meeting",
        agent_code="meeting-agent",
        input_data={"transcript": "待办-跟进渠道"},
    )
    assert [step.tool_code for step in plan.steps if step.type == "tool"] == [
        "summarize_meeting",
        "extract_action_items",
    ]

