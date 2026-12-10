#!/usr/bin/env bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/railway" <<'CLI'
#!/usr/bin/env bash
set -euo pipefail
case "$1" in
  up) printf '{"deploymentId":"11111111-1111-4111-8111-111111111111"}\n' ;;
  deployment) printf '[{"id":"22222222-2222-4222-8222-222222222222","status":"SUCCESS"},{"id":"11111111-1111-4111-8111-111111111111","status":"%s"}]\n' "$FIXTURE_STATUS" ;;
  *) exit 2 ;;
esac
CLI
chmod +x "$tmp/railway"
export PATH="$tmp:$PATH" RAILWAY_TOKEN=fixture
export RAILWAY_PROJECT_ID=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa
export RAILWAY_ENVIRONMENT_ID=bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb
export RAILWAY_SERVICE_ID=cccccccc-cccc-4ccc-8ccc-cccccccccccc
export GITHUB_RUN_ID=1 GITHUB_RUN_ATTEMPT=1 GITHUB_SHA=fixture GITHUB_STEP_SUMMARY="$tmp/summary"
bash -n scripts/deploy_staging.sh
FIXTURE_STATUS=SUCCESS bash scripts/deploy_staging.sh
grep -q '11111111-1111-4111-8111-111111111111 reached SUCCESS' "$GITHUB_STEP_SUMMARY"
if FIXTURE_STATUS=FAILED bash scripts/deploy_staging.sh; then
  echo 'A failed target deployment incorrectly passed because another deployment succeeded.' >&2
  exit 1
fi
if RAILWAY_TOKEN= FIXTURE_STATUS=SUCCESS bash scripts/deploy_staging.sh; then
  echo 'A missing token incorrectly passed.' >&2
  exit 1
fi
