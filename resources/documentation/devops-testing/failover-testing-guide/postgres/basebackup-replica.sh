#!/usr/bin/env bash
set -euo pipefail

TARGET_DIR="${TARGET_DIR:-/var/lib/postgresql/data}"
: "${UPSTREAM_HOST:?set UPSTREAM_HOST}"
: "${SLOT_NAME:?set SLOT_NAME}"
: "${APPLICATION_NAME:?set APPLICATION_NAME}"

rm -rf "$TARGET_DIR"/* "$TARGET_DIR"/.[!.]* "$TARGET_DIR"/..?* 2>/dev/null || true
pg_basebackup -h "$UPSTREAM_HOST" -U replicator -D "$TARGET_DIR" -Fp -Xs -P -R -C -S "$SLOT_NAME"
sed -i "s|^primary_conninfo = .*|primary_conninfo = 'host=${UPSTREAM_HOST} port=5432 user=replicator password=replicator-pass application_name=${APPLICATION_NAME}'|" "$TARGET_DIR/postgresql.auto.conf"
