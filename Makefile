# Run `make check` before every commit. All targets work from this folder.
RUN = uv run --frozen

.PHONY: check setup lint types layers lengths docs test format test-integration db migrate api worker up \
	web e2e browser-tests

check: lint types layers lengths docs test web

setup:
	cd server && uv sync
	cd web && npm ci
	cd web && npx playwright install chromium

lint:
	cd server && $(RUN) ruff check .
	cd server && $(RUN) ruff format --check .

types:
	cd server && $(RUN) pyright

layers:
	cd server && $(RUN) lint-imports

lengths:
	cd server && $(RUN) python -m checks.file_length

docs:
	cd server && $(RUN) python -m checks.docs

test:
	cd server && $(RUN) pytest -m "not integration"

web:
	cd web && npm run lint
	cd web && npm run types
	cd web && npm test
	cd web && npm run build

# Browser tests. Playwright itself starts the API and the web app.
e2e: db migrate browser-tests

# The same tests when the database is already running and migrated, as in CI.
browser-tests:
	cd web && npm run e2e

format:
	cd server && $(RUN) ruff format .
	cd server && $(RUN) ruff check --fix .
	cd web && npm run format

test-integration:
	cd server && $(RUN) pytest -m integration

db:
	docker compose up -d --wait db

migrate:
	cd server && $(RUN) alembic upgrade head

api:
	cd server && $(RUN) uvicorn --factory sonder.api.app:create_app --reload

worker:
	cd server && $(RUN) python -m sonder.worker

up:
	docker compose up --build
