#!/bin/sh
set -e

echo "host replication replicator 0.0.0.0/0 scram-sha-256" >> "$PGDATA/pg_hba.conf"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
CREATE USER replicator WITH REPLICATION LOGIN PASSWORD 'replicator-pass';
CREATE USER probe WITH LOGIN PASSWORD 'probe-pass';
CREATE TABLE failover_probe (
  seq integer PRIMARY KEY,
  inserted_at timestamptz NOT NULL DEFAULT now()
);
GRANT USAGE ON SCHEMA public TO probe;
GRANT SELECT, INSERT ON failover_probe TO probe;
SQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -c "SELECT pg_reload_conf();"
