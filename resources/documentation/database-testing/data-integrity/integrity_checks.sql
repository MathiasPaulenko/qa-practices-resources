-- Data integrity checks for a Postgres orders schema.
-- Companion to https://qapractices.com/documentation/data-integrity/
-- Each query should return zero rows on healthy data; run them after every
-- ETL job, migration and backup restore.

-- 1. Entity uniqueness: no two customers share the same email.
SELECT email, COUNT(*) AS occurrences
FROM customers
GROUP BY email
HAVING COUNT(*) > 1;

-- 2. Referential integrity: no order points at a deleted or missing customer.
SELECT o.order_id
FROM orders o
LEFT JOIN customers c ON c.customer_id = o.customer_id
WHERE c.customer_id IS NULL;

-- 3. Nullability: required fields must be populated.
SELECT order_id
FROM orders
WHERE order_id IS NULL
   OR customer_id IS NULL
   OR total IS NULL;

-- 4. Business invariant: order total equals the sum of its line items.
SELECT o.order_id, o.total, SUM(li.quantity * li.unit_price) AS calculated_total
FROM orders o
JOIN order_items li ON li.order_id = o.order_id
GROUP BY o.order_id, o.total
HAVING o.total <> SUM(li.quantity * li.unit_price);

-- 5. Reconciliation: row counts and totals must match between source and target.
-- Run on both databases and compare the two results.
SELECT
    COUNT(*)          AS row_count,
    COALESCE(SUM(total), 0) AS total_sum,
    MD5(STRING_AGG(MD5(order_id::text), '' ORDER BY order_id)) AS id_checksum
FROM orders;

-- 6. Temporal integrity: no versioned record ends before it starts.
SELECT customer_id, valid_from, valid_to
FROM customer_addresses
WHERE valid_to IS NOT NULL AND valid_to < valid_from;
