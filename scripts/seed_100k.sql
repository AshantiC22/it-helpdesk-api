-- Adds 100,000 fake tickets so EXPLAIN ANALYZE has real volume.
WITH req AS (
    SELECT array_agg(id) AS ids FROM people WHERE role = 'requester'
),
tech AS (
    SELECT array_agg(id) AS ids FROM people WHERE role = 'technician'
),
raw AS MATERIALIZED (
    SELECT g AS n,
           (ARRAY['hardware','software','network','account'])[1 + floor(random() * 4)::int] AS category,
           (ARRAY['low','medium','high','urgent'])[1 + floor(random() * 4)::int] AS priority,
           (ARRAY['open','in_progress','waiting_on_user','resolved','closed'])[1 + floor(random() * 5)::int] AS status,
           now() - random() * interval '365 days' AS created_at
    FROM generate_series(1, 100000) AS g
)
INSERT INTO tickets (title, category, priority, status, created_at,
                     due_at, resolved_at, requester_id, technician_id)
SELECT 'Seed ticket ' || n,
       category, priority, status, created_at,
       created_at + CASE priority
                        WHEN 'urgent' THEN interval '4 hours'
                        WHEN 'high'   THEN interval '1 day'
                        WHEN 'medium' THEN interval '3 days'
                        ELSE               interval '7 days'
                    END,
       CASE WHEN status IN ('resolved', 'closed')
            THEN least(now(), created_at + random() * interval '48 hours') END,
       req.ids[1 + floor(random() * array_length(req.ids, 1))::int],
       CASE WHEN status <> 'open'
            THEN tech.ids[1 + floor(random() * array_length(tech.ids, 1))::int] END
FROM raw, req, tech;