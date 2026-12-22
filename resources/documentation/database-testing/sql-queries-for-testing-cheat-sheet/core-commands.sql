-- ============================================================
-- Core commands — SQL Queries for Testing Cheat Sheet
-- https://qapractices.com/documentation/sql-queries-for-testing-cheat-sheet/
-- Schema assumed: users / orders / products
-- ============================================================

-- SELECT Basics
SELECT * FROM users;
SELECT id, name, email FROM users;
SELECT * FROM users LIMIT 10;
SELECT * FROM users LIMIT 10 OFFSET 20;
SELECT DISTINCT status FROM orders;
SELECT * FROM users ORDER BY created_at DESC;
SELECT * FROM users ORDER BY name ASC, created_at DESC;

-- WHERE Clauses
SELECT * FROM users WHERE age > 18;
SELECT * FROM users WHERE status = 'active';
SELECT * FROM users WHERE age >= 18 AND age <= 65;
SELECT * FROM users WHERE status != 'deleted';
SELECT * FROM users WHERE role IN ('admin', 'editor');
SELECT * FROM users WHERE status NOT IN ('deleted', 'banned');
SELECT * FROM orders WHERE total BETWEEN 100 AND 500;
SELECT * FROM users WHERE email LIKE '%@gmail.com';
SELECT * FROM users WHERE name LIKE 'J%';
SELECT * FROM users WHERE name LIKE '_ohn';
SELECT * FROM users WHERE deleted_at IS NULL;
SELECT * FROM users WHERE phone IS NOT NULL;
SELECT * FROM users WHERE status = 'active' AND (role = 'admin' OR role = 'editor');

-- JOINs
SELECT u.name, o.total FROM users u INNER JOIN orders o ON u.id = o.user_id;
SELECT u.name, o.total FROM users u LEFT JOIN orders o ON u.id = o.user_id;
SELECT u.name, o.total FROM users u RIGHT JOIN orders o ON u.id = o.user_id;
SELECT u.name, o.total FROM users u FULL OUTER JOIN orders o ON u.id = o.user_id;
SELECT u.name, o.total, p.product_name
FROM users u
INNER JOIN orders o ON u.id = o.user_id
INNER JOIN products p ON o.product_id = p.id;

-- Aggregation
SELECT COUNT(*) FROM users;
SELECT COUNT(*) FROM users WHERE status = 'active';
SELECT role, COUNT(*) FROM users GROUP BY role;
SELECT SUM(total) FROM orders;
SELECT AVG(total) FROM orders WHERE status = 'completed';
SELECT MIN(price), MAX(price) FROM products;
SELECT user_id, COUNT(*), SUM(total) FROM orders GROUP BY user_id;
SELECT user_id, COUNT(*) as order_count
FROM orders
GROUP BY user_id
HAVING COUNT(*) > 5;
SELECT status, role, COUNT(*)
FROM users
GROUP BY status, role
ORDER BY status, role;

-- Subqueries
SELECT * FROM users WHERE id = (SELECT user_id FROM orders WHERE total > 1000 LIMIT 1);
SELECT * FROM users WHERE id IN (SELECT user_id FROM orders WHERE status = 'pending');
SELECT * FROM users u WHERE EXISTS (SELECT 1 FROM orders o WHERE o.user_id = u.id);
SELECT u.name, (SELECT COUNT(*) FROM orders o WHERE o.user_id = u.id) as order_count
FROM users u;

-- CRUD Operations
INSERT INTO users (name, email, role) VALUES ('John', 'john@test.com', 'user');
INSERT INTO users (name, email) VALUES ('Jane', 'jane@test.com'), ('Bob', 'bob@test.com');
UPDATE users SET status = 'active' WHERE id = 1;
UPDATE users SET role = 'admin', updated_at = NOW() WHERE email = 'john@test.com';
DELETE FROM users WHERE id = 1;
DELETE FROM users WHERE status = 'deleted' AND deleted_at < '2025-01-01';
UPDATE users SET deleted_at = NOW() WHERE id = 1;  -- soft delete, recommended for testing
