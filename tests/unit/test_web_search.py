from unittest.mock import MagicMock, patch

from adapters.search.web_search import DuckDuckGoSearchAdapter
from services.planner.plan_builder import build_execution_plan
from services.research.service import ResearchService


def test_research_plan_uses_web_search() -> None:
    plan = build_execution_plan(
        task_id="t_research",
        agent_code="research-agent",
        input_data={"query": "智能电热水壶竞品"},
    )
    assert [step.type for step in plan.steps] == ["tool", "skill"]
    assert plan.steps[0].tool_code == "web_search"
    assert plan.steps[0].risk_level == "R1"
    assert plan.steps[1].risk_level == "R2"


def test_duckduckgo_adapter_parses_real_payload_shape() -> None:
    payload = {
        "Heading": "Electric kettle",
        "AbstractText": "An electric kettle heats water.",
        "AbstractURL": "https://example.com/kettle",
        "AbstractSource": "Wikipedia",
        "RelatedTopics": [
            {"Text": "Competitor A - smart kettle", "FirstURL": "https://example.com/a"},
            {"Text": "Competitor B - market overview", "FirstURL": "https://example.com/b"},
        ],
        "Results": [],
    }
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = payload

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.get.return_value = mock_response

    with patch("adapters.search.web_search.httpx.Client", return_value=mock_client):
        result = DuckDuckGoSearchAdapter().search("electric kettle", limit=5)

    assert result["provider"] == "duckduckgo"
    assert result["hit_count"] >= 2
    assert result["hits"][0]["url"] == "https://example.com/kettle"
    mock_client.get.assert_called_once()
    assert "api.duckduckgo.com" in str(mock_client.get.call_args)


def test_compose_report_only_uses_search_hits() -> None:
    report = ResearchService().compose_report(
        query="竞品对比",
        search_payload={
            "provider": "duckduckgo",
            "hits": [
                {
                    "title": "Brand X",
                    "snippet": "Market share rising",
                    "url": "https://example.com/x",
                    "source": "DuckDuckGo",
                }
            ],
        },
    )
    assert "Brand X" in report["answer"]
    assert report["sources"][0]["url"] == "https://example.com/x"
    assert report["report"]["hit_count"] == 1
