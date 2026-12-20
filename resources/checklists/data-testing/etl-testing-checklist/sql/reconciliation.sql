-- Reconciliation pack for the orders batch.
-- Runs against the sqlite warehouse produced by tools/etl_harness.py.
-- Every query answers one question: can you account for each source row?

-- 1. Bucket census: every staged row lands in exactly one bucket.
SELECT bucket, COUNT(*) AS rows
FROM load_audit
GROUP BY bucket
ORDER BY bucket;

-- 2. The accounting identity: staged rows must equal accounted rows.
SELECT
  (SELECT COUNT(*) FROM staging_orders) AS source_rows,
  (SELECT COUNT(*) FROM load_audit) AS accounted_rows,
  (SELECT COUNT(*) FROM staging_orders) = (SELECT COUNT(*) FROM load_audit) AS fully_accounted;

-- 3. Control totals per currency: staged amounts split by destination bucket.
-- A total that mixes currencies reconciles nothing, so always group first.
SELECT s.currency,
       ROUND(SUM(CAST(s.total AS REAL)), 2) AS source_total,
       IFNULL(ROUND(SUM(CASE WHEN a.bucket = 'loaded' THEN CAST(s.total AS REAL) END), 2), 0) AS loaded_total,
       IFNULL(ROUND(SUM(CASE WHEN a.bucket = 'rejected' THEN CAST(s.total AS REAL) END), 2), 0) AS rejected_total,
       IFNULL(ROUND(SUM(CASE WHEN a.bucket = 'filtered' THEN CAST(s.total AS REAL) END), 2), 0) AS filtered_total,
       IFNULL(ROUND(SUM(CASE WHEN a.bucket = 'deduplicated' THEN CAST(s.total AS REAL) END), 2), 0) AS deduplicated_total
FROM staging_orders s
JOIN load_audit a ON a.staging_rowid = s.rowid
GROUP BY s.currency
ORDER BY s.currency;

-- 4. Cross-check: fact table rows match the loaded bucket in the audit trail.
SELECT
  (SELECT COUNT(*) FROM fact_orders) AS fact_rows,
  (SELECT COUNT(*) FROM load_audit WHERE bucket = 'loaded') AS audit_loaded_rows,
  (SELECT COUNT(*) FROM fact_orders) = (SELECT COUNT(*) FROM load_audit WHERE bucket = 'loaded') AS fact_matches_audit;

-- 5. Quarantine visibility: rejected rows carry their rejection reason.
SELECT rejection_reason, COUNT(*) AS rows
FROM quarantine_orders
GROUP BY rejection_reason
ORDER BY rejection_reason;
