-- Data integrity checks for the lab's target schema.
-- Each targeted query returns zero rows on healthy data.
-- Run them after ETL jobs, migrations, restores and continuous syncs.

-- @check duplicate_customer_email
SELECT email, COUNT(*) AS occurrences
FROM target.customers
GROUP BY email
HAVING COUNT(*) > 1;

-- @check orphan_orders
SELECT o.order_id, o.customer_id
FROM target.orders o
LEFT JOIN target.customers c ON c.customer_id = o.customer_id
WHERE c.customer_id IS NULL;

-- @check null_required_order_fields
SELECT order_id, customer_id, total_cents
FROM target.orders
WHERE order_id IS NULL
   OR customer_id IS NULL
   OR total_cents IS NULL;

-- @check order_total_invariant
SELECT
  o.order_id,
  o.total_cents,
  COALESCE(SUM(li.quantity * li.unit_price_cents), 0) AS calculated_total_cents
FROM target.orders o
LEFT JOIN target.order_items li ON li.order_id = o.order_id
GROUP BY o.order_id, o.total_cents
HAVING o.total_cents IS NOT NULL
   AND o.total_cents <> COALESCE(SUM(li.quantity * li.unit_price_cents), 0);

-- @check temporal_inversions
SELECT customer_id, valid_from, valid_to
FROM target.customer_addresses
WHERE valid_to IS NOT NULL
  AND valid_to < valid_from;

-- @reconciliation orders
SELECT
  'source' AS store,
  COUNT(*) AS row_count,
  COALESCE(SUM(total_cents), 0) AS total_cents_sum,
  MD5(STRING_AGG(MD5(order_id::text || '|' || customer_id::text || '|' || COALESCE(total_cents::text, 'NULL')), '' ORDER BY order_id)) AS row_checksum
FROM source.orders
UNION ALL
SELECT
  'target' AS store,
  COUNT(*) AS row_count,
  COALESCE(SUM(total_cents), 0) AS total_cents_sum,
  MD5(STRING_AGG(MD5(order_id::text || '|' || customer_id::text || '|' || COALESCE(total_cents::text, 'NULL')), '' ORDER BY order_id)) AS row_checksum
FROM target.orders;
