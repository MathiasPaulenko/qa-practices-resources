-- GDPR-aligned masking rules for PostgreSQL 16 (customers, orders, payments).
-- Apply inside an Airflow DAG or dbt post-hook before exposing the QA copy.

BEGIN;

CREATE TEMP TABLE user_id_map AS
SELECT user_id, 80000 + row_number() OVER (ORDER BY user_id) AS masked_id
FROM customers;

UPDATE customers c SET
  full_name     = 'User ' || m.masked_id,
  email         = left(md5(c.email::text), 8) || '@example.com',
  phone         = '+49-XXX-XXX-XX' || right(c.phone, 2),
  address       = 'Lindenallee ' || (m.masked_id % 90 + 10) || ', Munich',
  date_of_birth = date_trunc('year', c.date_of_birth)::date,
  tax_id        = 'DE' || lpad((m.masked_id * 7919 % 900000000 + 100000000)::text, 9, '0')
FROM user_id_map m WHERE c.user_id = m.user_id;

UPDATE orders   o SET user_id = m.masked_id FROM user_id_map m WHERE o.user_id = m.user_id;
UPDATE payments p SET user_id = m.masked_id FROM user_id_map m WHERE p.user_id = m.user_id;
UPDATE payments SET credit_card = '5500 0000 0000 ' || lpad((payment_id % 9000 + 1000)::text, 4, '0');

COMMIT;
