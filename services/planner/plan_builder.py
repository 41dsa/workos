from uuid import uuid4

from domain.task.entities import ExecutionPlan, PlanStep


def build_execution_plan(*, task_id: str, agent_code: str | None, input_data: dict | None) -> ExecutionPlan:
    """Build a deterministic plan for Stage 4. Full LLM planner lands with Runtime Gateway."""
    input_data = input_data or {}
    plan_id = f"plan_{uuid4().hex[:12]}"

    if agent_code == "sales-agent" or (agent_code is None and _looks_like_inquiry(input_data)):
        steps = [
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
    elif agent_code == "scm-agent":
        steps = [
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
    elif agent_code == "customer-service-agent":
        # CS complaint path: query PG → create ticket (R3) → draft → reply (R4 approval).
        steps = [
            PlanStep(
                id="step_1",
                title="查询客户",
                type="tool",
                tool_code="query_customer",
                risk_level="R1",
            ),
            PlanStep(
                id="step_2",
                title="查询订单",
                type="tool",
                dependencies=["step_1"],
                tool_code="query_order",
                risk_level="R1",
            ),
            PlanStep(
                id="step_3",
                title="查询物流",
                type="tool",
                dependencies=["step_2"],
                tool_code="query_logistics",
                risk_level="R1",
            ),
            PlanStep(
                id="step_4",
                title="创建客服工单",
                type="tool",
                dependencies=["step_3"],
                tool_code="create_ticket",
                risk_level="R3",
            ),
            PlanStep(
                id="step_5",
                title="起草客户回复",
                # WorkOS Tools 查数/建单；起草走 Runtime（Dify 工作流），失败回退本地模板。
                type="runtime_draft",
                dependencies=["step_4"],
                risk_level="R2",
            ),
            PlanStep(
                id="step_6",
                title="回复客户",
                type="tool",
                dependencies=["step_5"],
                tool_code="reply_customer",
                risk_level="R4",
            ),
        ]
    elif agent_code == "knowledge-agent":
        # Phase 1: WorkOS orchestrates; Dify Runtime owns RAG + LLM (R1/R2 auto, no forced approval).
        steps = [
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
    elif agent_code == "data-agent":
        # Phase 2: stats Tools → Business API/Service → PG; R1/R2 auto, no warehouse / no SQL.
        steps = [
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
    elif agent_code == "research-agent":
        # Phase 3: web_search Adapter (real HTTP) → report in Task.output; R1/R2 auto.
        steps = [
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
    elif agent_code == "content-agent":
        # Phase 4: draft to PG (R2) → polish skill → publish (R4 approval).
        steps = [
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
    elif agent_code == "meeting-agent":
        # Phase 5: summarize + action items to PG; R1/R2 auto, no forced approval.
        steps = [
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


def _looks_like_inquiry(input_data: dict) -> bool:
    text = str(input_data.get("query") or input_data.get("text") or "").lower()
    return "询盘" in text or "acme" in text or "x100" in text
