# Run `make check` before every commit. All targets work from this folder.
RUN = uv run --frozen

.PHONY: eval client check setup lint types layers lengths docs test format test-integration db migrate migrations migration-reorder api worker up \
	web e2e browser-tests backup restore restore-test

check: lint types layers lengths docs migrations test web

setup:
	cd server && uv sync
	cd web && npm ci
	$(MAKE) client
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

# Scores an AI model on made-up notes; see server/evals. Not part of check.
eval:
	cd server && $(RUN) python -m evals $(if $(MODEL),--model $(MODEL)) \
		$(if $(ANSWERS),--answers $(abspath $(ANSWERS)))

# One line of migrations, named after their issues.
migrations:
	cd server && $(RUN) python -m checks.migrations

# Run after merging main, to put your new migration after main's newest one.
migration-reorder:
	git fetch origin main
	cd server && git ls-tree --name-only origin/main migrations/versions/ | \
		$(RUN) python -m checks.reorder_migration

test:
	cd server && $(RUN) pytest -m "not integration and not restore"

# The web app's API client, made from the server and not saved in git. The npm
# scripts that need it make it themselves; see web/package.json.
client:
	cd web && npm run client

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

# See backup/README.md.
backup:
	docker compose run --rm backup

restore:
	docker compose stop api worker
	docker compose run --rm restore $(FILE) $(if $(filter yes,$(REPLACE)),--replace)

# A real backup and restore, in containers and data of its own.
restore-test:
	cd server && $(RUN) pytest -m restore
