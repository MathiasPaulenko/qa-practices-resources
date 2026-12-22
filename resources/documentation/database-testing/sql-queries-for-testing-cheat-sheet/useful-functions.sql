-- ============================================================
-- Useful Functions — dialect notes in comments
-- ============================================================

-- String functions
SELECT UPPER(name), LOWER(email), LENGTH(name), CONCAT(first_name, ' ', last_name) FROM users;
SELECT SUBSTRING(email, 1, INSTR(email, '@') - 1) FROM users;  -- INSTR is MySQL; PostgreSQL: POSITION('@' IN email)

-- Date functions
SELECT NOW(), CURRENT_DATE, CURRENT_TIMESTAMP;
SELECT DATE(created_at), YEAR(created_at), MONTH(created_at) FROM orders;
SELECT * FROM orders WHERE created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY);  -- MySQL; PostgreSQL: NOW() - INTERVAL '7 days'

-- Conditional
SELECT name, CASE WHEN status = 'active' THEN 'Active' ELSE 'Inactive' END as status_label FROM users;
