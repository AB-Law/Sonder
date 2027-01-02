# Run `make check` before every commit. All targets work from this folder.
RUN = uv run --frozen

# The ports you set for Docker apply to these commands too.
-include .env
# Only those that are set: an empty one would not be a port.
$(foreach port,SONDER_DB_PORT SONDER_API_PORT SONDER_WEB_PORT,$(if $($(port)),$(eval export $(port))))

.PHONY: eval client check setup lint types layers lengths docs test format test-integration db migrate migrations api worker up \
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

# Migrations are named after their issues, and unordered ones must not clash.
migrations:
	cd server && $(RUN) python -m checks.migrations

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

# The same tests when the database is already running and migrated, as in CI,
# which runs them in parts: SHARD=1/2 is the first half.
browser-tests:
	cd web && npm run e2e $(if $(SHARD),-- --shard=$(SHARD))

format:
	cd server && $(RUN) ruff format .
	cd server && $(RUN) ruff check --fix .
	cd web && npm run format

# Four at a time, each with databases of its own. A file stays with one worker,
# so what its tests share is made once. The speed tests then run one at a time:
# beside other tests the clock times those too. -rA shows the times they took.
test-integration:
	cd server && $(RUN) pytest -m "integration and not speed" -n 4 --dist loadfile
	cd server && $(RUN) pytest -m "integration and speed" -rA

db:
	docker compose up -d --wait db

migrate:
	cd server && $(RUN) alembic upgrade heads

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
