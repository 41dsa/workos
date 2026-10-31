"""Unified seed entrypoint: python -m scripts.seed"""

from scripts.seed_agent_platform import seed as seed_agent_platform
from scripts.seed_business import seed as seed_business
from scripts.seed_customer_service import seed as seed_customer_service
from scripts.seed_identity import seed as seed_identity
from scripts.seed_knowledge import seed as seed_knowledge
from scripts.seed_policies import seed as seed_policies
from scripts.seed_content_meeting import seed as seed_content_meeting
from scripts.seed_research import seed as seed_research
from scripts.seed_tasks import seed as seed_tasks
from scripts.seed_observability import seed as seed_observability
from scripts.seed_workflows import seed as seed_workflows


def main() -> None:
    seed_identity()
    seed_agent_platform()
    seed_policies()
    seed_tasks()
    seed_knowledge()
    seed_business()
    seed_customer_service()
    seed_research()
    seed_content_meeting()
    seed_workflows()
    seed_observability()


if __name__ == "__main__":
    main()
