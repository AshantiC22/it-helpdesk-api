# IT Helpdesk API

[![tests](https://github.com/AshantiC22/it-helpdesk-api/actions/workflows/tests.yml/badge.svg)](https://github.com/AshantiC22/it-helpdesk-api/actions/workflows/tests.yml)

Back end for a school district IT helpdesk: staff submit tickets, technicians work them, and managers pull reports. Business rules are enforced in the database itself, every endpoint is covered by tests that run on each push, and the report queries were measured and indexed at 100,000 tickets.

**Stack:** Python 3.12, FastAPI, PostgreSQL 16, Docker Compose, pytest, GitHub Actions

## Run it locally

```bash
git clone https://github.com/AshantiC22/it-helpdesk-api.git
cd it-helpdesk-api
cp .env.example .env
docker compose up -d --build
```

Then open http://localhost:8000/docs for the interactive API docs. The database is on `localhost:5435`.

## Run the tests

```bash
docker compose exec api python -m pytest -v -p no:cacheprovider
```

Tests run against a separate test database that is reset before each test, so they never touch real data. GitHub Actions runs the same tests on every push.

## Database

```mermaid
erDiagram
    people  ||--o{ tickets  : "requests"
    people  |o--o{ tickets  : "works on"
    people  |o--o{ devices  : "is assigned"
    devices |o--o{ tickets  : "is reported on"
    tickets ||--o{ comments : "has"
    people  ||--o{ comments : "writes"

    people {
        int id PK
        text full_name
        text email UK
        text role
        text building
        timestamptz joined_at
    }
    devices {
        int id PK
        text asset_tag
        text type
        text building
        text room
        text status
        int assigned_to FK "nullable"
    }
    tickets {
        int id PK
        text title
        text description "nullable"
        text category
        text priority
        text status
        timestamptz created_at
        timestamptz due_at
        timestamptz resolved_at "nullable"
        text resolution_note "nullable"
        int requester_id FK
        int technician_id FK "nullable"
        int device_id FK "nullable"
    }
    comments {
        int id PK
        int ticket_id FK
        int author_id FK
        text body
        timestamptz created_at
        boolean is_internal
    }
```

**Rules the database enforces on its own,** no matter which client sends the data:
- A device can have only one unresolved ticket at a time (partial unique index)
- A ticket can't be resolved before it was created (CHECK)
- Category, priority, and status must come from fixed lists (CHECK)
- No two people can share an email (UNIQUE)
- People with ticket or comment history can't be deleted (ON DELETE RESTRICT)

**Rules the API enforces:** due dates are set from priority, an open ticket can't jump straight to resolved, and resolving a ticket requires a resolution note.

## API

| Method | Path | What it does |
|---|---|---|
| GET | `/health` | API and database status |
| POST, GET | `/people` | register and list people |
| POST, GET | `/devices` | add and list devices |
| POST, GET | `/tickets` | create and list tickets |
| GET | `/tickets/{ticket_id}` | one ticket |
| GET, POST | `/tickets/{ticket_id}/comments` | list and add comments |
| PATCH | `/tickets/{ticket_id}/assign` | assign a technician |
| PATCH | `/tickets/{ticket_id}/status` | change status |
| GET | `/reports/overdue` | 50 most overdue open tickets |
| GET | `/reports/workload` | tickets per technician, including those with none |
| GET | `/reports/resolution-time` | average hours to resolve by category and priority, last 30 days |
| GET | `/reports/repeat-devices` | devices with the most tickets, ranked with ties |

## Performance

Measured with `EXPLAIN ANALYZE` on 100,000 tickets: the overdue report went from about 65 ms to 0.17 ms (a top-N query plus a partial index), and the resolution-time report from 12.7 ms to 3.15 ms (an index on `resolved_at`). Query plans and details are in [docs/performance.md](docs/performance.md).

## Design decisions

**Which columns can be NULL?** Only values that can genuinely be missing: a ticket's
technician (not assigned yet), device (account tickets have none), `resolved_at` and
`resolution_note` (not resolved yet), `description` (the title may say it all), and a
device's `assigned_to` (back in the pool). Everything else is `NOT NULL`.

**TEXT with a CHECK, or lookup tables?** TEXT with a CHECK. The lists are short and rarely
change, so simplicity and no JOINs win. I'd switch to lookup tables if values changed often
or each value needed its own data, like due hours.

**Is the due date calculated or stored?** Stored. The API sets `due_at` once, from the
priority (urgent 4 hours, high 1 day, medium 3 days, low 5 days), because a DEFAULT can't
read other columns. Storing it means old deadlines don't move if the rules change later,
and the overdue report is a simple comparison on one column.

**What happens when a person is deleted?** The database refuses (`ON DELETE RESTRICT`) if
they submitted tickets, are assigned tickets, or wrote comments, so history is never lost
(rule R10). Devices they had become unassigned (`ON DELETE SET NULL`). Comments are deleted
with their ticket (`ON DELETE CASCADE`), because a comment means nothing on its own.

**Is a building plain text or its own table?** Plain text. A small district has few
buildings. I'd switch to a `buildings` table if we needed more about each building, or if
typos like "Purvis Elem" vs "Purvis Elementary" started splitting reports.

**Secure by default:** `comments.is_internal` defaults to `true`, so if the code forgets to
set it, a technician's private note is never shown to the requester.

## Project layout

```
api/app/                     FastAPI app (main.py, db.py)
api/tests/                   pytest tests
db/                          schema and seed data, run on the database's first start
reports/                     the four report queries as plain SQL
scripts/                     100,000-row seed and EXPLAIN ANALYZE scripts
docs/performance.md          query performance write-up
.github/workflows/tests.yml  CI
```