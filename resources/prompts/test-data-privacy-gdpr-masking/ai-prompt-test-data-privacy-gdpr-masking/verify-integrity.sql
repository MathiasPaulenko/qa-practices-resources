-- Run after masking. Every query must return 0 violations.

SELECT 'orphan orders' AS check_name, count(*) AS violations
FROM orders o LEFT JOIN customers c ON o.user_id = c.user_id
WHERE c.user_id IS NULL;

SELECT 'orphan payments' AS check_name, count(*) AS violations
FROM payments p LEFT JOIN customers c ON p.user_id = c.user_id
WHERE c.user_id IS NULL;

SELECT 'reversible emails' AS check_name, count(*) AS violations
FROM customers WHERE email ~ '^[a-z]+\.[a-z]+@';
