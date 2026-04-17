# Alembic Demo — FastAPI · SQLModel · Multi-Schema PostgreSQL

A working example repo that shows how to use Alembic to manage
migrations across several PostgreSQL schemas from a single migration
history, with a FastAPI + SQLModel application on top. This is the
companion repo for the *Schema Sorcery* presentation.

## What you get

    alembic_demo/
    ├── .env                               local dev config (committed for demo)
    ├── .env.example
    ├── .gitignore
    ├── .github/workflows/
    │   ├── migrations.yml                 apply migrations to dev / qa / prod
    │   └── ci.yml                         up → down → up reversibility check
    ├── alembic/
    │   ├── env.py                         the brain — picks the schema
    │   ├── script.py.mako
    │   └── versions/
    │       ├── 0001_initial_schema.py     create users, documents
    │       ├── 0002_add_role_to_users.py  linear change
    │       ├── 0003a_add_user_bio.py      ← alice's branch
    │       ├── 0003b_add_document_tags.py ← bob's branch
    │       └── 0004_merge_bio_tags.py     ← the merge
    ├── alembic.ini
    ├── app/
    │   ├── config.py                      DB_ENV → schema mapping
    │   ├── db.py                          connect-time SET search_path
    │   ├── models.py                      SQLModel tables (head state)
    │   └── main.py                        FastAPI routes
    ├── docker-compose.yml                 one-command Postgres
    ├── Makefile                           common commands
    ├── pyproject.toml
    └── README.md

## Quickstart

Prerequisites: Docker (with docker-compose), Python 3.11+, and `make`.

    # 1. clone + install
    pip install -e .

    # 2. start Postgres (reads docker-compose.yml; no config needed)
    make up

    # 3. apply migrations to all three schemas
    make migrate-all

    # 4. check where each schema stands
    make current

    # 5. (optional) run the FastAPI app against the dev schema
    make api
    # then curl http://localhost:8000/health

After step 3 you should see three schemas (`mdr`, `mdr_dev`, `mdr_qa`),
each containing `users`, `documents`, and their own `alembic_version`
table — all four migration files applied, ending at revision
`0004_merge_bio_tags`.

## The interesting part  ·  the merge

The `versions/` folder contains a realistic branching scenario. After
`0002_add_role`, the graph forks:

    0001 ── 0002 ──┬── 0003a  (alice: add bio)   ──┐
                   │                                ├── 0004 (merge)
                   └── 0003b  (bob:   add tags)  ──┘

### How the branch happened

Two developers started feature work from the same parent revision.

- Alice checked out a branch, ran `alembic revision -m "add bio to
  users"`, wrote `0003a_add_user_bio.py`. Her file's `down_revision`
  points to `"0002_add_role"`.
- Bob, on a different branch, ran `alembic revision -m "add tags to
  documents"`, wrote `0003b_add_document_tags.py`. Also pointing to
  `"0002_add_role"`.

Both branches landed in main. Now `alembic heads` returns *two*
revisions and `alembic upgrade head` refuses to run:

    $ alembic heads
    0003a_add_user_bio (head)
    0003b_add_document_tags (head)

    $ alembic upgrade head
    ERROR: Multiple heads are present; please specify a specific target
    revision.

### How the merge was produced

One `alembic merge` call generates the merge revision:

    $ alembic merge -m "merge alice's bio and bob's tags" \
          0003a_add_user_bio 0003b_add_document_tags
    Generating versions/..._0004_merge_bio_tags....py  ...  done

The generated file — `0004_merge_bio_tags.py` — has an empty
`upgrade()` and `downgrade()`. It exists only to rejoin the graph.
Its `down_revision` is a tuple of the two parents:

    down_revision = ("0003a_add_user_bio", "0003b_add_document_tags")

After the merge is committed, `alembic heads` returns exactly one
revision again, and `alembic upgrade head` advances cleanly through
the whole graph.

### See it for yourself

    make heads            # should show exactly 1 head (0004)
    make history          # visualise the full DAG including the fork

## Multi-schema, one migration history

The routing trick — what lets a single migration history drive
`mdr`, `mdr_dev`, and `mdr_qa` — lives in `alembic/env.py`. At the
top of every Alembic run it reads `DB_ENV`, maps it to a schema
name, and then executes:

    CREATE SCHEMA IF NOT EXISTS "<schema>";
    SET search_path TO "<schema>", public;

From that point on, unqualified identifiers in the migration files
(e.g. `CREATE TABLE users`) resolve to the target schema. The
migration files themselves never mention a schema name. One history,
many realms.

    make migrate-dev     # → mdr_dev
    make migrate-qa      # → mdr_qa
    make migrate-prod    # → mdr

Each schema keeps its own `alembic_version` table inside itself, so
the three environments can be at different revisions.

## CI / CD

Two workflows under `.github/workflows/`:

- **`ci.yml`** runs on every PR. It spins up a Postgres service
  container, applies `alembic upgrade head`, checks that exactly one
  head exists (catches unmerged branches), then performs an
  `upgrade → downgrade → upgrade` sanity pass. If any downgrade is
  silently broken, the final upgrade will fail or produce a
  mismatched schema.

- **`migrations.yml`** is the real apply. Pushes to `main` apply
  against `dev` automatically. Release tags (`v*`) apply against
  `qa`. Production is a manual `workflow_dispatch` gated by required
  reviewers, with an `alembic upgrade head --sql` dry-run printed
  first for audit.

## Adopting this on an existing database

If one of your environments already has the tables — because someone
created them by hand before you adopted Alembic — you do **not** want
to run `alembic upgrade head`; it would try to create tables that
already exist. Instead, stamp the database at the revision that
matches its current shape:

    DB_ENV=prod alembic stamp 0001_initial

This writes a row to `alembic_version` without executing any
migration code. Future migrations will then apply normally.

## Common chores

    make up                # start postgres
    make down              # stop postgres (keep data)
    make reset             # stop, wipe, restart (fresh database)
    make migrate-all       # apply to every schema
    make current           # show revision of every schema
    make history           # show the DAG
    make heads             # show heads (expect 1)
    make sql-preview       # print SQL for upgrade head, do not execute
    make downgrade-test    # up → down → up against dev
    make api               # run the FastAPI app on dev

## Notes for production

This is a teaching repo. Before putting a pattern like this into
production, consider:

- Uncomment `.env` in `.gitignore`. Committing `.env` is fine here
  because the values are local-only; it is not fine on a real project.
- Add required reviewers to your `prod` GitHub Environment and
  restrict who can dispatch `migrations.yml` against it.
- Add a backup step before the apply on `prod` — a simple
  `pg_dump` into an artifact is usually enough for peace of mind.
- Consider enabling `transaction_per_migration=True` in `env.py` if
  you have multiple migrations running per release; that flag is
  already enabled in this demo.
