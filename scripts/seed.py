"""Unified seed entrypoint: python -m scripts.seed"""

from scripts.seed_agent_platform import seed as seed_agent_platform
from scripts.seed_identity import seed as seed_identity


def main() -> None:
    seed_identity()
    seed_agent_platform()


if __name__ == "__main__":
    main()
