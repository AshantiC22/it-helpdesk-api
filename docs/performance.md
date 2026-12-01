# Query performance

Measured with EXPLAIN (ANALYZE, BUFFERS) on 100,040 tickets
(seed: scripts/seed_100k.sql), PostgreSQL 16.

## Report 1: overdue tickets

| Version | Rows read from tickets | Pages | Time |
|---|---|---|---|
| Original (all overdue tickets, sorted on disk) | 59,556 | 1,391 | ~65 ms |
| ORDER BY due_at + LIMIT 20 | 59,556 | 1,391 | 27.8 ms |
| + partial index on due_at | 20 | 22 | 0.17 ms |

Index: `idx_tickets_open_due ON tickets (due_at) WHERE status NOT IN ('resolved', 'closed')`

Why it got faster: the report used to fetch every overdue ticket, about 60% of
the table, and sort them all on disk. A dashboard only needs the worst ones, so
it now sorts by due date and stops early (the endpoint returns 50; measured
here with 20). The partial index keeps unresolved tickets already sorted by due
date, so Postgres reads the first rows from the index and stops instead of
reading the whole table.

## Report 3: resolution time, last 30 days

| Version | Scan | Time |
|---|---|---|
| No index | Seq Scan, 96,564 rows discarded | 12.7 ms |
| Index on resolved_at | Bitmap Index Scan | 3.15 ms |

Index: `idx_tickets_resolved_at ON tickets (resolved_at)`

Why it got faster: without an index, Postgres read every ticket to find the
3.5% resolved in the last 30 days. The index lets it go straight to those rows.
The gain is about 4x, not more, because the matching rows are spread across
almost every page and the grouping step still has to run.