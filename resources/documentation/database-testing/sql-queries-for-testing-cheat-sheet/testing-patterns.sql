-- ============================================================
-- Database Testing Patterns — verification queries for QA
-- Run inside a transaction that rolls back, or on a read replica.
-- ============================================================

-- Verify Data After API Call
SELECT * FROM users WHERE email = 'newuser@test.com';           -- after POST /api/users
SELECT name, updated_at FROM users WHERE id = 1;                -- after PUT /api/users/1
SELECT deleted_at FROM users WHERE id = 1;                      -- after DELETE /api/users/1 (soft delete)

-- Verify Referential Integrity
SELECT o.* FROM orders o                                        -- orphaned records
LEFT JOIN users u ON o.user_id = u.id
WHERE u.id IS NULL;
SELECT * FROM orders WHERE user_id NOT IN (SELECT id FROM users);

-- Verify Data Consistency
SELECT email, COUNT(*) FROM users GROUP BY email HAVING COUNT(*) > 1;      -- duplicate emails
SELECT * FROM users WHERE status NOT IN ('active', 'inactive', 'banned', 'deleted');  -- invalid status
SELECT * FROM orders WHERE created_at > NOW();                              -- future dates
SELECT * FROM orders WHERE total < 0;                                       -- negative values

-- Test Data Cleanup
DELETE FROM users WHERE email LIKE '%test%';
ALTER TABLE users AUTO_INCREMENT = 1;                          -- MySQL
TRUNCATE TABLE temp_test_data;

-- Orphaned order items after order deletion
SELECT oi.id
FROM order_items oi
LEFT JOIN orders o ON oi.order_id = o.id
WHERE o.id IS NULL;

-- Index usage on the user email lookup (PostgreSQL)
EXPLAIN ANALYZE
SELECT id FROM users WHERE email = 'qa@example.com';
