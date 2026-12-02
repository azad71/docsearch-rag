.PHONY: up down dev worker lint lint-fix format

up:
	docker compose up -d qdrant redis

down:
	docker compose down

dev:
	cd backend && uv run uvicorn app.main:app --reload

worker:
	cd backend && uv run celery -A app.worker.worker:celery_app worker --loglevel=info --pool=threads

lint:
	uv run ruff check backend

lint-fix:
	uv run ruff check --fix backend

format:
	uv run ruff format backend
