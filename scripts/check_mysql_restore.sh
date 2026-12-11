#!/usr/bin/env bash
# Restore synthetic CI data into a separate schema; never run against a live DB.
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${MYSQL_PASSWORD:-}" == synthetic-mysql-test-pass && "${MYSQL_ROOT_PASSWORD:-}" == synthetic-root-test-pass ]] || {
  echo "Refusing backup drill outside the disposable CI fixture" >&2; exit 1;
}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mysql_ci() {
  docker compose exec -T mysql sh -ec 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot --batch --raw --skip-column-names "$@"' sh "$@"
}
docker compose exec -T mysql sh -ec 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysqldump -uroot --single-transaction --no-tablespaces --set-gtid-purged=OFF opspilot' > "$work/backup.sql"
test -s "$work/backup.sql"
mysql_ci -e 'CREATE DATABASE opspilot_restore_ci'
mysql_ci opspilot_restore_ci < "$work/backup.sql"
for table in telemetry incident_state incident_audit simulation_queue_guard simulation_jobs simulation_jobs_archive; do
  # Every table has a primary key in its first column.
  mysql_ci opspilot -e "SELECT * FROM \`$table\` ORDER BY 1" > "$work/original"
  mysql_ci opspilot_restore_ci -e "SELECT * FROM \`$table\` ORDER BY 1" > "$work/restored"
  cmp "$work/original" "$work/restored"
  printf 'Restored and compared %s (%s rows)\n' "$table" "$(wc -l < "$work/restored")"
done
echo "Synthetic MySQL backup/restore verified."
