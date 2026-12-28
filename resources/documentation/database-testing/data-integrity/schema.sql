-- Lab schema for the data-integrity companion.
-- The source schema has constraints; the target schema deliberately does not.
-- That mirrors many warehouse/restored-database situations: bad rows can land,
-- so the checks below have to find them.

DROP SCHEMA IF EXISTS source CASCADE;
DROP SCHEMA IF EXISTS target CASCADE;
CREATE SCHEMA source;
CREATE SCHEMA target;

CREATE TABLE source.customers (
    customer_id integer PRIMARY KEY,
    email text NOT NULL UNIQUE,
    full_name text NOT NULL
);

CREATE TABLE source.orders (
    order_id integer PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES source.customers(customer_id),
    total_cents integer NOT NULL,
    ordered_at date NOT NULL
);

CREATE TABLE source.order_items (
    order_id integer NOT NULL REFERENCES source.orders(order_id),
    line_no integer NOT NULL,
    quantity integer NOT NULL,
    unit_price_cents integer NOT NULL,
    PRIMARY KEY (order_id, line_no)
);

CREATE TABLE source.customer_addresses (
    customer_id integer PRIMARY KEY REFERENCES source.customers(customer_id),
    valid_from date NOT NULL,
    valid_to date
);

CREATE TABLE target.customers (
    customer_id integer,
    email text,
    full_name text
);

CREATE TABLE target.orders (
    order_id integer,
    customer_id integer,
    total_cents integer,
    ordered_at date
);

CREATE TABLE target.order_items (
    order_id integer,
    line_no integer,
    quantity integer,
    unit_price_cents integer
);

CREATE TABLE target.customer_addresses (
    customer_id integer,
    valid_from date,
    valid_to date
);
