"""Seed Runtime / Model / Tool / Skill / Agent baseline data."""

from __future__ import annotations

import uuid

from sqlalchemy import select

from infrastructure.db.models.agent import (
    AgentKnowledgeSpaceModel,
    AgentModel,
    AgentSkillModel,
    AgentToolModel,
    AgentVersionModel,
)
from infrastructure.db.models.knowledge import KnowledgeSpaceModel
from infrastructure.db.models.runtime import (
    ModelRegistryModel,
    RuntimeModel,
    RuntimeResourceModel,
)
from infrastructure.db.models.skill import SkillModel, SkillToolModel, SkillVersionModel
from infrastructure.db.models.tool import ToolModel, ToolVersionModel
from infrastructure.db.session import SessionLocal
from scripts import seed_identity as identity_seed

ALLEN_ID = identity_seed.USERS[0]["id"]
DEPT_SALES_ID = identity_seed.DEPT_SALES_ID
DEPT_OPS_ID = identity_seed.DEPT_OPS_ID

RUNTIME_MOCK_ID = uuid.UUID("55555555-5555-5555-5555-555555555501")
MODEL_MOCK_ID = uuid.UUID("55555555-5555-5555-5555-555555555502")
KNOWLEDGE_PRODUCT_ID = uuid.UUID("55555555-5555-5555-5555-555555555503")
RUNTIME_DIFY_ID = uuid.UUID("55555555-5555-5555-5555-555555555511")
RUNTIME_COZE_ID = uuid.UUID("55555555-5555-5555-5555-555555555512")
RUNTIME_N8N_ID = uuid.UUID("55555555-5555-5555-5555-555555555513")
RUNTIME_LANGGRAPH_ID = uuid.UUID("55555555-5555-5555-5555-555555555514")
RUNTIME_DEEPSEEK_ID = uuid.UUID("55555555-5555-5555-5555-555555555515")
RUNTIME_DIFY_DEFAULT_RESOURCE_ID = uuid.UUID("55555555-5555-5555-5555-555555555521")
RUNTIME_COZE_DEFAULT_RESOURCE_ID = uuid.UUID("55555555-5555-5555-5555-555555555522")
RUNTIME_LANGGRAPH_DEFAULT_RESOURCE_ID = uuid.UUID("55555555-5555-5555-5555-555555555524")
# CS Agent 起草回复：优先 DeepSeek 真实 LLM；Dify Resource 仍保留可选
RUNTIME_DIFY_CS_DRAFT_RESOURCE_ID = uuid.UUID("55555555-5555-5555-5555-555555555523")
RUNTIME_DEEPSEEK_CS_DRAFT_RESOURCE_ID = uuid.UUID("55555555-5555-5555-5555-555555555525")

TOOL_IDS = {
    "CRM.getCustomer": uuid.UUID("66666666-6666-6666-6666-666666666601"),
    "ERP.getProduct": uuid.UUID("66666666-6666-6666-6666-666666666602"),
    "ERP.getInventory": uuid.UUID("66666666-6666-6666-6666-666666666603"),
    "ERP.getPrice": uuid.UUID("66666666-6666-6666-6666-666666666604"),
    "CRM.createOpportunity": uuid.UUID("66666666-6666-6666-6666-666666666605"),
    "CRM.sendMessage": uuid.UUID("66666666-6666-6666-6666-666666666606"),
    "ERP.getOrders": uuid.UUID("66666666-6666-6666-6666-666666666607"),
    "OA.notify": uuid.UUID("66666666-6666-6666-6666-666666666608"),
}

SKILL_INQUIRE_QUOTE_ID = uuid.UUID("77777777-7777-7777-7777-777777777701")
SKILL_KNOWLEDGE_QA_ID = uuid.UUID("77777777-7777-7777-7777-777777777702")
SKILL_SUPPLIER_RISK_ID = uuid.UUID("77777777-7777-7777-7777-777777777703")
SKILL_DATA_ANALYSIS_ID = uuid.UUID("77777777-7777-7777-7777-777777777704")
SKILL_RESEARCH_ID = uuid.UUID("77777777-7777-7777-7777-777777777705")
SKILL_CS_COMPLAINT_ID = uuid.UUID("77777777-7777-7777-7777-777777777706")
SKILL_CONTENT_ID = uuid.UUID("77777777-7777-7777-7777-777777777707")
SKILL_MEETING_ID = uuid.UUID("77777777-7777-7777-7777-777777777708")
DATA_AGENT_ID = uuid.UUID("88888888-8888-8888-8888-888888888810")
RESEARCH_AGENT_ID = uuid.UUID("88888888-8888-8888-8888-888888888811")
CONTENT_AGENT_ID = uuid.UUID("88888888-8888-8888-8888-888888888812")
MEETING_AGENT_ID = uuid.UUID("88888888-8888-8888-8888-888888888813")
CS_AGENT_ID = uuid.UUID("88888888-8888-8888-8888-888888888802")

AGENT_DEFS = [
    {
        "id": uuid.UUID("88888888-8888-8888-8888-888888888801"),
        "name": "销售 Agent",
        "code": "sales-agent",
        "goal": "处理客户询盘、报价与 CRM 跟进",
        "role": "销售数字员工",
        "department_id": DEPT_SALES_ID,
        "risk_level": "R4",
        "skill_ids": [SKILL_INQUIRE_QUOTE_ID],
        "tool_codes": [
            "CRM.getCustomer",
            "ERP.getProduct",
            "ERP.getInventory",
            "ERP.getPrice",
            "CRM.createOpportunity",
            "CRM.sendMessage",
        ],
        "knowledge_ids": [KNOWLEDGE_PRODUCT_ID],
    },
    {
        "id": CS_AGENT_ID,
        "name": "客服 Agent",
        "code": "customer-service-agent",
        "goal": "处理物流滞留等客诉：查客户/订单/物流、建工单、起草回复，对外回复需 R4 审批",
        "role": "客服数字员工",
        "department_id": DEPT_OPS_ID,
        "risk_level": "R4",
        # 查单/建单走 WorkOS Tools；起草走 DeepSeek 真实 LLM（无 Key 时回退本地模板）
        "runtime_id": RUNTIME_DEEPSEEK_ID,
        "version_config": {
            "draft_resource_id": str(RUNTIME_DEEPSEEK_CS_DRAFT_RESOURCE_ID),
            "draft_resource_external_id": "cs-reply-draft",
            "enable_runtime_draft": True,
        },
        "skill_ids": [SKILL_CS_COMPLAINT_ID],
        "tool_codes": [],
        "knowledge_ids": [KNOWLEDGE_PRODUCT_ID],
    },
    {
        "id": uuid.UUID("88888888-8888-8888-8888-888888888803"),
        "name": "供应链 Agent",
        "code": "scm-agent",
        "goal": "识别供应链风险并生成采购建议",
        "role": "供应链数字员工",
        "department_id": DEPT_OPS_ID,
        "risk_level": "R3",
        "skill_ids": [SKILL_SUPPLIER_RISK_ID],
        "tool_codes": ["ERP.getOrders", "ERP.getInventory", "ERP.getProduct", "OA.notify"],
        "knowledge_ids": [],
    },
    {
        "id": uuid.UUID("88888888-8888-8888-8888-888888888804"),
        "name": "人事 Agent",
        "code": "hr-agent",
        "goal": "支持招聘筛选与候选人沟通",
        "role": "HR 数字员工",
        "department_id": DEPT_OPS_ID,
        "risk_level": "R3",
        "skill_ids": [],
        "tool_codes": [],
        "knowledge_ids": [],
    },
    {
        "id": uuid.UUID("88888888-8888-8888-8888-888888888805"),
        "name": "市场增长 Agent",
        "code": "gtm-agent",
        "goal": "支持市场分析与 Campaign 策划",
        "role": "GTM 数字员工",
        "department_id": DEPT_SALES_ID,
        "risk_level": "R2",
        "skill_ids": [],
        "tool_codes": [],
        "knowledge_ids": [],
    },
    {
        "id": uuid.UUID("88888888-8888-8888-8888-888888888806"),
        "name": "产品研发 Agent",
        "code": "ipd-agent",
        "goal": "跟踪项目风险与里程碑",
        "role": "IPD 数字员工",
        "department_id": DEPT_OPS_ID,
        "risk_level": "R2",
        "skill_ids": [],
        "tool_codes": [],
        "knowledge_ids": [],
    },
    {
        "id": uuid.UUID("88888888-8888-8888-8888-888888888807"),
        "name": "企业知识 Agent",
        "code": "knowledge-agent",
        "goal": "基于企业知识库进行权限内问答，经 Dify RAG 生成回答并引用来源",
        "role": "知识数字员工",
        "department_id": DEPT_OPS_ID,
        "risk_level": "R1",
        "runtime_id": RUNTIME_DIFY_ID,
        "skill_ids": [SKILL_KNOWLEDGE_QA_ID],
        "tool_codes": [],
        "knowledge_ids": [KNOWLEDGE_PRODUCT_ID],
    },
    {
        "id": uuid.UUID("88888888-8888-8888-8888-888888888808"),
        "name": "运营 Agent",
        "code": "operations-agent",
        "goal": "协调日常运营任务与异常处理",
        "role": "运营数字员工",
        "department_id": DEPT_OPS_ID,
        "risk_level": "R2",
        "skill_ids": [],
        "tool_codes": [],
        "knowledge_ids": [],
    },
    {
        "id": uuid.UUID("88888888-8888-8888-8888-888888888809"),
        "name": "财务 Agent",
        "code": "finance-agent",
        "goal": "支持财务核对与高风险审批辅助",
        "role": "财务数字员工",
        "department_id": DEPT_OPS_ID,
        "risk_level": "R5",
        "skill_ids": [],
        "tool_codes": [],
        "knowledge_ids": [],
    },
    {
        "id": DATA_AGENT_ID,
        "name": "数据分析 Agent",
        "code": "data-agent",
        "goal": "基于客服运营表统计订单/销售/工单/物流，生成结论与建议（不直连 SQL）",
        "role": "数据分析数字员工",
        "department_id": DEPT_OPS_ID,
        "risk_level": "R2",
        "skill_ids": [SKILL_DATA_ANALYSIS_ID],
        "tool_codes": [],
        "knowledge_ids": [],
    },
    {
        "id": RESEARCH_AGENT_ID,
        "name": "研究 Agent",
        "code": "research-agent",
        "goal": "公开网页检索竞品/市场信息，整理带来源的研究报告（R1/R2 自动）",
        "role": "研究数字员工",
        "department_id": DEPT_OPS_ID,
        "risk_level": "R2",
        "skill_ids": [SKILL_RESEARCH_ID],
        "tool_codes": [],
        "knowledge_ids": [],
    },
    {
        "id": CONTENT_AGENT_ID,
        "name": "内容运营 Agent",
        "code": "content-agent",
        "goal": "根据 brief 生成渠道文案草稿并写入 PG，对外发布需 R4 审批",
        "role": "内容数字员工",
        "department_id": DEPT_SALES_ID,
        "risk_level": "R4",
        "skill_ids": [SKILL_CONTENT_ID],
        "tool_codes": [],
        "knowledge_ids": [],
    },
    {
        "id": MEETING_AGENT_ID,
        "name": "会议文档 Agent",
        "code": "meeting-agent",
        "goal": "根据会议笔记生成纪要与行动项并写入 PG（R1/R2 自动）",
        "role": "会议数字员工",
        "department_id": DEPT_OPS_ID,
        "risk_level": "R2",
        "skill_ids": [SKILL_MEETING_ID],
        "tool_codes": [],
        "knowledge_ids": [],
    },
]


def _ensure_agent_tool(session, *, agent_id: uuid.UUID, tool_id: uuid.UUID) -> None:
    existing = session.scalar(
        select(AgentToolModel).where(
            AgentToolModel.agent_id == agent_id,
            AgentToolModel.tool_id == tool_id,
        )
    )
    if existing is not None:
        return
    session.add(
        AgentToolModel(
            id=uuid.uuid4(),
            agent_id=agent_id,
            tool_id=tool_id,
        )
    )


def _ensure_tool(session, *, tool_id: uuid.UUID, name: str, code: str, risk_level: str) -> None:
    if session.get(ToolModel, tool_id) is not None:
        return
    session.add(
        ToolModel(
            id=tool_id,
            name=name,
            code=code,
            type="api",
            description=f"Mock enterprise tool {code}",
            input_schema={"type": "object"},
            output_schema={"type": "object"},
            endpoint=f"mock://{code}",
            risk_level=risk_level,
            timeout_ms=30000,
            retry_policy={"max_attempts": 3, "backoff": "exponential"},
            enabled=True,
            version=1,
        )
    )
    session.flush()
    session.add(
        ToolVersionModel(
            id=uuid.uuid4(),
            tool_id=tool_id,
            version=1,
            input_schema={"type": "object"},
            output_schema={"type": "object"},
            endpoint=f"mock://{code}",
            config={},
            status="published",
        )
    )


def seed() -> None:
    session = SessionLocal()
    try:
        if session.get(RuntimeModel, RUNTIME_MOCK_ID) is None:
            session.add(
                RuntimeModel(
                    id=RUNTIME_MOCK_ID,
                    name="Mock Runtime",
                    code="mock-runtime",
                    provider="custom",
                    endpoint="mock://runtime",
                    auth_config={},
                    config={},
                    capabilities=["plan", "tool", "stream"],
                    status="active",
                )
            )

        for runtime_id, name, code, provider, endpoint, capabilities, config in [
            (
                RUNTIME_DIFY_ID,
                "Dify Runtime",
                "dify-runtime",
                "dify",
                None,
                ["agent", "workflow", "rag"],
                {"streaming": False},
            ),
            (
                RUNTIME_COZE_ID,
                "Coze Runtime",
                "coze-runtime",
                "coze",
                None,
                ["agent", "bot"],
                {"bot_id": None, "user_id": None},
            ),
            (
                RUNTIME_N8N_ID,
                "n8n Runtime",
                "n8n-runtime",
                "n8n",
                None,
                ["workflow", "integration"],
                {},
            ),
            (
                RUNTIME_LANGGRAPH_ID,
                "LangGraph Runtime",
                "langgraph-runtime",
                "langgraph",
                None,
                ["agent", "stateful", "hitl"],
                {"graph_id": None, "assistant_id": None},
            ),
            (
                RUNTIME_DEEPSEEK_ID,
                "DeepSeek Runtime",
                "deepseek-runtime",
                "deepseek",
                "https://api.deepseek.com",
                ["chat", "draft", "llm"],
                {
                    "model": "deepseek-flash",
                    "api_path": "/responses",
                    "max_output_tokens": 2048,
                    "reasoning_effort": "none",
                    "temperature": 0.3,
                },
            ),
        ]:
            existing_runtime = session.get(RuntimeModel, runtime_id)
            if existing_runtime is None:
                # DeepSeek：有 DEEPSEEK_API_KEY 则直接 active，否则 disconnected（填 .env 后即可用）
                initial_status = "disconnected"
                if provider == "deepseek":
                    from infrastructure.config.settings import get_settings

                    if get_settings().deepseek_api_key.strip():
                        initial_status = "active"
                session.add(
                    RuntimeModel(
                        id=runtime_id,
                        name=name,
                        code=code,
                        provider=provider,
                        endpoint=endpoint,
                        auth_config={},
                        config=config,
                        capabilities=capabilities,
                        status=initial_status,
                    )
                )
            elif provider == "deepseek":
                # 保持可配置的 model；缺省或旧默认 deepseek-chat → deepseek-flash
                # 统一切到 Responses API（/responses）
                merged_config = dict(existing_runtime.config or {})
                current_model = str(merged_config.get("model") or "").strip()
                if not current_model or current_model == "deepseek-chat":
                    merged_config["model"] = "deepseek-flash"
                merged_config["api_path"] = "/responses"
                if "max_output_tokens" not in merged_config:
                    merged_config["max_output_tokens"] = 2048
                if "reasoning_effort" not in merged_config:
                    merged_config["reasoning_effort"] = "none"
                if "temperature" not in merged_config:
                    merged_config["temperature"] = 0.3
                existing_runtime.config = merged_config
                if not (existing_runtime.endpoint or "").strip() and endpoint:
                    existing_runtime.endpoint = endpoint

        # Default RuntimeResources (Workflow / Bot / Graph) — not a workflow editor
        default_resources = [
            (
                RUNTIME_DIFY_DEFAULT_RESOURCE_ID,
                RUNTIME_DIFY_ID,
                "workflow",
                "default",
                "Default Dify Workflow",
                {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "customer": {"type": "string"},
                        "product": {"type": "string"},
                        "quantity": {"type": "number"},
                    },
                },
                {"reply": {"type": "string"}},
            ),
            (
                RUNTIME_DIFY_CS_DRAFT_RESOURCE_ID,
                RUNTIME_DIFY_ID,
                "workflow",
                "cs-reply-draft",
                "客服回复起草（Dify）",
                {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "draft_prompt": {"type": "string"},
                        "customer_no": {"type": "string"},
                        "order_no": {"type": "string"},
                        "tracking_no": {"type": "string"},
                        "ticket_no": {"type": "string"},
                        "local_draft": {"type": "string"},
                    },
                },
                {"reply": {"type": "string"}},
            ),
            (
                RUNTIME_DEEPSEEK_CS_DRAFT_RESOURCE_ID,
                RUNTIME_DEEPSEEK_ID,
                "chat",
                "cs-reply-draft",
                "客服回复起草（DeepSeek）",
                {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "draft_prompt": {"type": "string"},
                        "customer_no": {"type": "string"},
                        "order_no": {"type": "string"},
                        "tracking_no": {"type": "string"},
                        "ticket_no": {"type": "string"},
                        "local_draft": {"type": "string"},
                    },
                },
                {"reply": {"type": "string"}},
            ),
            (
                RUNTIME_COZE_DEFAULT_RESOURCE_ID,
                RUNTIME_COZE_ID,
                "bot",
                "default",
                "Default Coze Bot",
                {"type": "object", "properties": {"query": {"type": "string"}}},
                {"reply": {"type": "string"}},
            ),
            (
                RUNTIME_LANGGRAPH_DEFAULT_RESOURCE_ID,
                RUNTIME_LANGGRAPH_ID,
                "graph",
                "default",
                "Default LangGraph",
                {"type": "object", "properties": {"query": {"type": "string"}}},
                {"reply": {"type": "string"}},
            ),
        ]
        for (
            resource_uuid,
            runtime_id,
            resource_type,
            external_id,
            name,
            input_schema,
            output_schema,
        ) in default_resources:
            if session.get(RuntimeResourceModel, resource_uuid) is None:
                session.add(
                    RuntimeResourceModel(
                        id=resource_uuid,
                        runtime_id=runtime_id,
                        resource_type=resource_type,
                        resource_id=external_id,
                        name=name,
                        version="1",
                        input_schema=input_schema,
                        output_schema=output_schema,
                        status="active",
                        metadata_={},
                    )
                )

        if session.get(ModelRegistryModel, MODEL_MOCK_ID) is None:
            session.add(
                ModelRegistryModel(
                    id=MODEL_MOCK_ID,
                    name="Mock LLM",
                    code="mock-llm",
                    provider="mock",
                    model_name="mock-gpt",
                    config={"temperature": 0.2},
                    enabled=True,
                )
            )

        if session.get(KnowledgeSpaceModel, KNOWLEDGE_PRODUCT_ID) is None:
            session.add(
                KnowledgeSpaceModel(
                    id=KNOWLEDGE_PRODUCT_ID,
                    name="产品与售后知识",
                    description="产品手册、售后政策与 FAQ",
                    visibility="internal",
                )
            )

        for tool_id, name, code, risk in [
            (TOOL_IDS["CRM.getCustomer"], "CRM Get Customer", "CRM.getCustomer", "R1"),
            (TOOL_IDS["ERP.getProduct"], "ERP Get Product", "ERP.getProduct", "R1"),
            (TOOL_IDS["ERP.getInventory"], "ERP Get Inventory", "ERP.getInventory", "R1"),
            (TOOL_IDS["ERP.getPrice"], "ERP Get Price", "ERP.getPrice", "R2"),
            (TOOL_IDS["CRM.createOpportunity"], "CRM Create Opportunity", "CRM.createOpportunity", "R3"),
            (TOOL_IDS["CRM.sendMessage"], "CRM Send Message", "CRM.sendMessage", "R4"),
            (TOOL_IDS["ERP.getOrders"], "ERP Get Orders", "ERP.getOrders", "R1"),
            (TOOL_IDS["OA.notify"], "OA Notify", "OA.notify", "R2"),
        ]:
            _ensure_tool(session, tool_id=tool_id, name=name, code=code, risk_level=risk)

        if session.get(SkillModel, SKILL_INQUIRE_QUOTE_ID) is None:
            session.add(
                SkillModel(
                    id=SKILL_INQUIRE_QUOTE_ID,
                    name="客户询盘报价处理",
                    code="inquire-quote",
                    description="判断客户询盘是否可以报价并生成建议",
                    input_schema={
                        "type": "object",
                        "properties": {
                            "customer": {"type": "string"},
                            "product": {"type": "string"},
                            "quantity": {"type": "integer"},
                        },
                    },
                    output_schema={"type": "object"},
                    risk_level="R4",
                    status="active",
                    current_version=1,
                )
            )
            session.flush()
            session.add(
                SkillVersionModel(
                    id=uuid.uuid4(),
                    skill_id=SKILL_INQUIRE_QUOTE_ID,
                    version=1,
                    input_schema={},
                    output_schema={},
                    config={},
                    status="published",
                )
            )
            for index, code in enumerate(
                [
                    "CRM.getCustomer",
                    "ERP.getProduct",
                    "ERP.getInventory",
                    "ERP.getPrice",
                    "CRM.createOpportunity",
                    "CRM.sendMessage",
                ]
            ):
                session.add(
                    SkillToolModel(
                        id=uuid.uuid4(),
                        skill_id=SKILL_INQUIRE_QUOTE_ID,
                        tool_id=TOOL_IDS[code],
                        sort_order=index,
                    )
                )

        if session.get(SkillModel, SKILL_KNOWLEDGE_QA_ID) is None:
            session.add(
                SkillModel(
                    id=SKILL_KNOWLEDGE_QA_ID,
                    name="产品知识问答",
                    code="product-knowledge-qa",
                    description="基于知识空间回答产品与售后问题",
                    input_schema={"type": "object", "properties": {"question": {"type": "string"}}},
                    output_schema={"type": "object"},
                    risk_level="R1",
                    status="active",
                    current_version=1,
                )
            )
            session.flush()
            session.add(
                SkillVersionModel(
                    id=uuid.uuid4(),
                    skill_id=SKILL_KNOWLEDGE_QA_ID,
                    version=1,
                    input_schema={},
                    output_schema={},
                    config={},
                    status="published",
                )
            )

        if session.get(SkillModel, SKILL_SUPPLIER_RISK_ID) is None:
            session.add(
                SkillModel(
                    id=SKILL_SUPPLIER_RISK_ID,
                    name="供应商延期风险研判",
                    code="supplier-delay-risk",
                    description="评估供应商延期对订单与库存的影响",
                    input_schema={"type": "object"},
                    output_schema={"type": "object"},
                    risk_level="R3",
                    status="active",
                    current_version=1,
                )
            )
            session.flush()
            session.add(
                SkillVersionModel(
                    id=uuid.uuid4(),
                    skill_id=SKILL_SUPPLIER_RISK_ID,
                    version=1,
                    input_schema={},
                    output_schema={},
                    config={},
                    status="published",
                )
            )
            for index, code in enumerate(
                ["ERP.getOrders", "ERP.getInventory", "ERP.getProduct", "OA.notify"]
            ):
                session.add(
                    SkillToolModel(
                        id=uuid.uuid4(),
                        skill_id=SKILL_SUPPLIER_RISK_ID,
                        tool_id=TOOL_IDS[code],
                        sort_order=index,
                    )
                )

        if session.get(SkillModel, SKILL_DATA_ANALYSIS_ID) is None:
            session.add(
                SkillModel(
                    id=SKILL_DATA_ANALYSIS_ID,
                    name="运营数据分析",
                    code="ops-data-analysis",
                    description="汇总订单/销售/工单/物流指标并生成结论建议",
                    input_schema={"type": "object", "properties": {"query": {"type": "string"}}},
                    output_schema={"type": "object"},
                    risk_level="R2",
                    status="active",
                    current_version=1,
                )
            )
            session.flush()
            session.add(
                SkillVersionModel(
                    id=uuid.uuid4(),
                    skill_id=SKILL_DATA_ANALYSIS_ID,
                    version=1,
                    input_schema={},
                    output_schema={},
                    config={},
                    status="published",
                )
            )

        if session.get(SkillModel, SKILL_CS_COMPLAINT_ID) is None:
            session.add(
                SkillModel(
                    id=SKILL_CS_COMPLAINT_ID,
                    name="客诉处理与回复起草",
                    code="cs-complaint-handling",
                    description="查询客户订单物流、创建工单并起草对外回复",
                    input_schema={
                        "type": "object",
                        "properties": {
                            "customer_no": {"type": "string"},
                            "order_no": {"type": "string"},
                            "tracking_no": {"type": "string"},
                        },
                    },
                    output_schema={"type": "object"},
                    risk_level="R4",
                    status="active",
                    current_version=1,
                )
            )
            session.flush()
            session.add(
                SkillVersionModel(
                    id=uuid.uuid4(),
                    skill_id=SKILL_CS_COMPLAINT_ID,
                    version=1,
                    input_schema={},
                    output_schema={},
                    config={},
                    status="published",
                )
            )

        if session.get(SkillModel, SKILL_CONTENT_ID) is None:
            session.add(
                SkillModel(
                    id=SKILL_CONTENT_ID,
                    name="内容成稿润色",
                    code="content-polish",
                    description="润色内容草稿摘要，准备发布审批",
                    input_schema={"type": "object", "properties": {"brief": {"type": "string"}}},
                    output_schema={"type": "object"},
                    risk_level="R2",
                    status="active",
                    current_version=1,
                )
            )
            session.flush()
            session.add(
                SkillVersionModel(
                    id=uuid.uuid4(),
                    skill_id=SKILL_CONTENT_ID,
                    version=1,
                    input_schema={},
                    output_schema={},
                    config={},
                    status="published",
                )
            )

        if session.get(SkillModel, SKILL_MEETING_ID) is None:
            session.add(
                SkillModel(
                    id=SKILL_MEETING_ID,
                    name="会议纪要整理",
                    code="meeting-minutes",
                    description="整理会议纪要与行动项输出",
                    input_schema={"type": "object", "properties": {"transcript": {"type": "string"}}},
                    output_schema={"type": "object"},
                    risk_level="R2",
                    status="active",
                    current_version=1,
                )
            )
            session.flush()
            session.add(
                SkillVersionModel(
                    id=uuid.uuid4(),
                    skill_id=SKILL_MEETING_ID,
                    version=1,
                    input_schema={},
                    output_schema={},
                    config={},
                    status="published",
                )
            )

        if session.get(SkillModel, SKILL_RESEARCH_ID) is None:
            session.add(
                SkillModel(
                    id=SKILL_RESEARCH_ID,
                    name="竞品市场研究",
                    code="competitor-market-research",
                    description="基于公开检索结果整理研究报告与来源",
                    input_schema={"type": "object", "properties": {"query": {"type": "string"}}},
                    output_schema={"type": "object"},
                    risk_level="R2",
                    status="active",
                    current_version=1,
                )
            )
            session.flush()
            session.add(
                SkillVersionModel(
                    id=uuid.uuid4(),
                    skill_id=SKILL_RESEARCH_ID,
                    version=1,
                    input_schema={},
                    output_schema={},
                    config={},
                    status="published",
                )
            )

        session.flush()

        for agent_def in AGENT_DEFS:
            agent_runtime_id = agent_def.get("runtime_id", RUNTIME_MOCK_ID)
            version_config = dict(agent_def.get("version_config") or {})
            existing_agent = session.get(AgentModel, agent_def["id"])
            if existing_agent is not None:
                existing_agent.name = agent_def["name"]
                existing_agent.description = agent_def["goal"]
                existing_agent.goal = agent_def["goal"]
                existing_agent.role = agent_def["role"]
                existing_agent.runtime_id = agent_runtime_id
                existing_agent.risk_level = agent_def["risk_level"]
                current_version = session.scalar(
                    select(AgentVersionModel).where(
                        AgentVersionModel.agent_id == agent_def["id"],
                        AgentVersionModel.version == existing_agent.current_version,
                    )
                )
                if current_version is not None and version_config:
                    merged = dict(current_version.config or {})
                    merged.update(version_config)
                    current_version.config = merged
                for tool_code in agent_def["tool_codes"]:
                    _ensure_agent_tool(
                        session,
                        agent_id=agent_def["id"],
                        tool_id=TOOL_IDS[tool_code],
                    )
                continue
            session.add(
                AgentModel(
                    id=agent_def["id"],
                    name=agent_def["name"],
                    code=agent_def["code"],
                    description=agent_def["goal"],
                    goal=agent_def["goal"],
                    role=agent_def["role"],
                    department_id=agent_def["department_id"],
                    runtime_id=agent_runtime_id,
                    status="published",
                    current_version=1,
                    risk_level=agent_def["risk_level"],
                    created_by=ALLEN_ID,
                )
            )
            session.flush()
            session.add(
                AgentVersionModel(
                    id=uuid.uuid4(),
                    agent_id=agent_def["id"],
                    version=1,
                    model_id=MODEL_MOCK_ID,
                    system_prompt=f"You are {agent_def['name']}.",
                    config=version_config,
                    status="published",
                    created_by=ALLEN_ID,
                )
            )
            for skill_id in agent_def["skill_ids"]:
                session.add(
                    AgentSkillModel(
                        id=uuid.uuid4(),
                        agent_id=agent_def["id"],
                        skill_id=skill_id,
                    )
                )
            for tool_code in agent_def["tool_codes"]:
                session.add(
                    AgentToolModel(
                        id=uuid.uuid4(),
                        agent_id=agent_def["id"],
                        tool_id=TOOL_IDS[tool_code],
                    )
                )
            for knowledge_id in agent_def["knowledge_ids"]:
                session.add(
                    AgentKnowledgeSpaceModel(
                        id=uuid.uuid4(),
                        agent_id=agent_def["id"],
                        knowledge_space_id=knowledge_id,
                    )
                )

        session.commit()
        agent_count = len(session.scalars(select(AgentModel.id)).all())
        print("Agent platform seed completed.")
        print(f"Agent count: {agent_count}")
        print("Agents:", ", ".join(item["code"] for item in AGENT_DEFS))
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
