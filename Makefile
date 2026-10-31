.PHONY: up down migrate seed api web test test-unit test-demo smoke fmt

up:
	docker compose up -d postgres redis minio

down:
	docker compose down

migrate:
	uv run alembic upgrade head

seed:
	uv run python -m scripts.seed

api:
	uv run uvicorn apps.api.app.main:app --reload --host 0.0.0.0 --port 8002

web:
	cd apps/web && npm run dev

test-unit:
	uv run pytest tests/unit -q

test-demo:
	uv run pytest tests/integration/test_demo_api.py tests/integration/test_six_scenario_acceptance.py -q

test:
	uv run pytest tests/unit tests/integration -q

smoke:
	uv run python -m scripts.smoke_demos

fmt:
	uv run ruff check --fix .
