"""Unified seed entrypoint: python -m scripts.seed"""

from scripts.seed_identity import seed


def main() -> None:
    seed()


if __name__ == "__main__":
    main()
