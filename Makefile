# Run `make check` before every commit. All targets work from this folder.
RUN = uv run --frozen

# The web client of the API. OUT is relative to web/.
CLIENT = src/api/generated
CACHE = node_modules/.cache
OUT = $(CLIENT)

.PHONY: client client-check check setup lint types layers lengths docs test format test-integration db migrate migrations migration-reorder api worker up \
	web e2e browser-tests

check: lint types layers lengths docs migrations test client-check web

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

# One line of migrations, named after their issues.
migrations:
	cd server && $(RUN) python -m checks.migrations

# Run after merging main, to put your new migration after main's newest one.
migration-reorder:
	git fetch origin main
	cd server && git ls-tree --name-only origin/main migrations/versions/ | \
		$(RUN) python -m checks.reorder_migration

test:
	cd server && $(RUN) pytest -m "not integration"

# Run this after changing what the API accepts or returns.
client:
	mkdir -p web/$(CACHE)
	cd server && $(RUN) python -m sonder.api.openapi > ../web/$(CACHE)/openapi.json
	cd web && CLIENT_OUT=$(OUT) npx openapi-ts

# Makes a fresh client and fails if the saved one differs.
client-check:
	$(MAKE) client OUT=$(CACHE)/client
	diff -ru web/$(CLIENT) web/$(CACHE)/client || \
		{ echo "The API client is out of date. Run: make client"; exit 1; }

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
