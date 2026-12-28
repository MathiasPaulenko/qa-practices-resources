INSERT INTO source.customers (customer_id, email, full_name) VALUES
  (1, 'ada@shop.test', 'Ada Torres'),
  (2, 'bruno@shop.test', 'Bruno Silva'),
  (3, 'carla@shop.test', 'Carla Mejia'),
  (4, 'dario@shop.test', 'Dario Klein'),
  (5, 'elena@shop.test', 'Elena Ruiz'),
  (6, 'fabian@shop.test', 'Fabian Sosa');

INSERT INTO source.orders (order_id, customer_id, total_cents, ordered_at) VALUES
  (1001, 1,  4999, DATE '2026-11-01'),
  (1002, 2, 10234, DATE '2026-11-01'),
  (1003, 1,  7789, DATE '2026-11-02'),
  (1004, 3, 25999, DATE '2026-11-03'),
  (1005, 4, 12050, DATE '2026-11-04'),
  (1006, 5,  4310, DATE '2026-11-05'),
  (1007, 6,  9999, DATE '2026-11-06'),
  (1008, 3,  6540, DATE '2026-11-07');

INSERT INTO source.order_items (order_id, line_no, quantity, unit_price_cents) VALUES
  (1001, 1, 1, 1999),
  (1001, 2, 2, 1500),
  (1002, 1, 1, 4234),
  (1002, 2, 2, 3000),
  (1003, 1, 3, 1599),
  (1003, 2, 1, 2992),
  (1004, 1, 2, 8999),
  (1004, 2, 1, 8001),
  (1005, 1, 5, 1990),
  (1005, 2, 1, 2100),
  (1006, 1, 1, 2310),
  (1006, 2, 2, 1000),
  (1007, 1, 3, 3333),
  (1008, 1, 2, 2270),
  (1008, 2, 1, 2000);

INSERT INTO source.customer_addresses (customer_id, valid_from, valid_to) VALUES
  (1, DATE '2025-01-01', NULL),
  (2, DATE '2025-02-10', NULL),
  (3, DATE '2025-03-15', DATE '2026-01-31'),
  (4, DATE '2025-04-20', NULL),
  (5, DATE '2025-05-05', DATE '2026-06-30'),
  (6, DATE '2025-06-12', NULL);
