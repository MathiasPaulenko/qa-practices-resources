-- Simulates an ETL rounding defect that rewrites line prices and then
-- recomputes order totals from those lines. The target remains internally
-- consistent, but no longer reconciles with source.
UPDATE target.order_items
SET unit_price_cents = unit_price_cents - 1
WHERE order_id IN (1001, 1004, 1007);

UPDATE target.orders o
SET total_cents = recalculated.calculated_total_cents
FROM (
  SELECT order_id, SUM(quantity * unit_price_cents) AS calculated_total_cents
  FROM target.order_items
  GROUP BY order_id
) AS recalculated
WHERE recalculated.order_id = o.order_id;
