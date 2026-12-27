#!/usr/bin/env bash
# Compatibility wrapper kept for older links. Disaster recovery is broader than
# failover; the executable laboratory in this companion is the failover drill suite.
set -euo pipefail

echo "dr-drill-runbook.sh now delegates to failover-drill-runbook.sh."
echo "Use the DR checklist/template resources for full backup-restore disaster recovery tests."
exec "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/failover-drill-runbook.sh" "$@"
