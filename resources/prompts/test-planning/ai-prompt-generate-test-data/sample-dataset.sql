-- Sample dataset: orders entity, 10 rows across the four categories
-- Category labels in comments; invalid rows are for expect_error tests.

-- VALID (60%)
INSERT INTO orders (id, customer_email, status, total_cents, currency, created_at) VALUES
  (1001, 'qa.order+001@example.test', 'paid',      4999,   'EUR', '2026-07-14T10:00:00Z'),
  (1002, 'qa.order+002@example.test', 'shipped',   12950,  'USD', '2026-07-14T11:30:00Z'),
  (1003, 'qa.order+003@example.test', 'pending',   250,    'GBP', '2026-07-15T08:00:00Z'),
  (1004, 'qa.order+004@example.test', 'cancelled', 76000,  'EUR', '2026-07-15T09:15:00Z');

-- BOUNDARY (20%)
INSERT INTO orders (id, customer_email, status, total_cents, currency, created_at) VALUES
  (2001, 'qa.order+free@example.test', 'paid',    0,            'EUR', '2024-02-29T00:00:00Z'),
  (2002, 'qa.order+max@example.test',  'paid',    2147483647,   'USD', '2026-03-10T02:00:00Z');

-- INVALID (15%) — expect_error
INSERT INTO orders (id, customer_email, status, total_cents, currency, created_at) VALUES
  (3001, 'notanemail',                  'paid',   4999,   'EUR', '2026-07-14T10:00:00Z'),
  (3002, 'qa.order+neg@example.test',   'paid',   -1,     'USD', '2026-07-14T10:00:00Z');

-- EDGE (5%)
INSERT INTO orders (id, customer_email, status, total_cents, currency, created_at) VALUES
  (4001, 'qa.order+epoch@example.test', 'paid',   1,      'EUR', '1970-01-01T00:00:00Z'),
  (4002, 'qa.order+xyz@example.test',   'paid',   100,    'XYZ', '2026-07-14T10:00:00Z');
