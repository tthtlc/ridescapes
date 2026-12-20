SHELL := /bin/bash
PY := backend/.venv/bin/python
PIP := backend/.venv/bin/pip
UVICORN := backend/.venv/bin/uvicorn

.PHONY: help setup migrate seed dev backend frontend test test-backend test-frontend e2e a11y lint typecheck openapi docker-up docker-seed docker-down

help:
	@echo "RideScapes targets"
	@echo "  make setup        Create backend venv, install Python + Node dependencies"
	@echo "  make migrate      Apply Alembic migrations to the local database"
	@echo "  make seed         Reset and seed sourced demo data (development only)"
	@echo "  make backend      Run FastAPI on :8000"
	@echo "  make frontend     Run Next.js on :3000"
	@echo "  make test         Backend + frontend unit tests"
	@echo "  make e2e          Playwright primary journeys"
	@echo "  make a11y         Playwright axe checks"
	@echo "  make openapi      Export docs/openapi.json"
	@echo "  make docker-up    Build and run Postgres/PostGIS, Redis, API and web"
	@echo "  make docker-seed  Seed the Docker stack with demo data"

setup:
	python3 -m venv backend/.venv
	$(PIP) install --upgrade pip
	$(PIP) install -e "backend[dev]"
	cd frontend && npm ci

migrate:
	cd backend && .venv/bin/alembic upgrade head

seed:
	cd backend && .venv/bin/python -m app.seeds.seed --reset

backend:
	cd backend && .venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

frontend:
	cd frontend && npm run dev

test: test-backend test-frontend

test-backend:
	cd backend && .venv/bin/pytest

test-frontend:
	cd frontend && npm test

e2e:
	cd frontend && npx playwright test tests/e2e/smoke.spec.ts

a11y:
	cd frontend && npx playwright test tests/e2e/accessibility.spec.ts

lint:
	cd backend && .venv/bin/ruff check app tests
	cd frontend && npm run typecheck

typecheck:
	cd frontend && npm run typecheck

openapi:
	cd backend && .venv/bin/python -m app.scripts.export_openapi

docker-up:
	docker compose up --build -d

docker-seed:
	docker compose --profile seed run --rm seed

docker-down:
	docker compose down
