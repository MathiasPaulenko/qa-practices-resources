-- Minimal controlled transition used by the lab: copy source into target.
-- The mutations then damage target in one known way at a time.
TRUNCATE target.order_items, target.orders, target.customer_addresses, target.customers;

INSERT INTO target.customers (customer_id, email, full_name)
SELECT customer_id, email, full_name FROM source.customers;

INSERT INTO target.orders (order_id, customer_id, total_cents, ordered_at)
SELECT order_id, customer_id, total_cents, ordered_at FROM source.orders;

INSERT INTO target.order_items (order_id, line_no, quantity, unit_price_cents)
SELECT order_id, line_no, quantity, unit_price_cents FROM source.order_items;

INSERT INTO target.customer_addresses (customer_id, valid_from, valid_to)
SELECT customer_id, valid_from, valid_to FROM source.customer_addresses;
