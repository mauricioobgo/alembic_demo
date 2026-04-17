# Convenience wrappers for the demo. Run `make help` for the full list.
#
# Every target assumes:
#   - You have docker + docker-compose installed
#   - You have the project installed in your active Python env
#     (`pip install -e .` once).
#   - Your shell has loaded .env, OR you ran `export $(cat .env | xargs)`
#     once. Most targets also work if you just trust the defaults in .env.

.PHONY: help up down reset migrate-dev migrate-qa migrate-prod migrate-all \
        current history heads api sql-preview downgrade-test

help:
	@echo "Alembic demo — make targets"
	@echo ""
	@echo "  make up              start Postgres via docker-compose"
	@echo "  make down            stop Postgres (keep data)"
	@echo "  make reset           stop, wipe data, restart Postgres"
	@echo ""
	@echo "  make migrate-dev     apply migrations to mdr_dev"
	@echo "  make migrate-qa      apply migrations to mdr_qa"
	@echo "  make migrate-prod    apply migrations to mdr"
	@echo "  make migrate-all     apply to all three schemas"
	@echo ""
	@echo "  make current         show current revision in every schema"
	@echo "  make history         show the full revision DAG"
	@echo "  make heads           show every head (expect 1 after merges)"
	@echo ""
	@echo "  make sql-preview     dry-run — print the SQL without executing"
	@echo "  make downgrade-test  up → down → up sanity test against dev"
	@echo ""
	@echo "  make api             run the FastAPI app against mdr_dev"

up:
	docker-compose up -d
	@echo ""
	@echo "Waiting for Postgres to accept connections..."
	@until docker exec alembic_demo_pg pg_isready -U postgres > /dev/null 2>&1; do sleep 1; done
	@echo "Postgres is ready. Next step: make migrate-all"

down:
	docker-compose down

reset:
	docker-compose down -v
	$(MAKE) up

migrate-dev:
	DB_ENV=dev alembic upgrade head

migrate-qa:
	DB_ENV=qa alembic upgrade head

migrate-prod:
	DB_ENV=prod alembic upgrade head

migrate-all: migrate-dev migrate-qa migrate-prod
	@echo ""
	@echo "All three schemas are at head."

current:
	@echo "--- mdr_dev ---"
	@DB_ENV=dev alembic current
	@echo ""
	@echo "--- mdr_qa ---"
	@DB_ENV=qa alembic current
	@echo ""
	@echo "--- mdr ---"
	@DB_ENV=prod alembic current

history:
	DB_ENV=dev alembic history --verbose

heads:
	DB_ENV=dev alembic heads --verbose

sql-preview:
	DB_ENV=dev alembic upgrade head --sql

# Sanity-check that every migration's downgrade actually works. Run this
# in CI to catch downgrades that are silently wrong.
downgrade-test:
	DB_ENV=dev alembic upgrade head
	DB_ENV=dev alembic downgrade base
	DB_ENV=dev alembic upgrade head
	@echo ""
	@echo "Up → down → up completed without error."

api:
	DB_ENV=dev uvicorn app.main:app --reload
