#!/usr/bin/env bash
set -euo pipefail

: "${RAILWAY_TOKEN:?Configure an environment-scoped staging token}"
uuid='^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$'
for id in "${RAILWAY_PROJECT_ID:-}" "${RAILWAY_ENVIRONMENT_ID:-}" "${RAILWAY_SERVICE_ID:-}"; do
  [[ "$id" =~ $uuid ]] || { echo "::error::Configure Railway staging target IDs."; exit 1; }
done
target=(--project "$RAILWAY_PROJECT_ID" --environment "$RAILWAY_ENVIRONMENT_ID" --service "$RAILWAY_SERVICE_ID")
marker="OpsPilot GitHub Actions $GITHUB_RUN_ID/$GITHUB_RUN_ATTEMPT ($GITHUB_SHA)"
response=$(railway up --detach --json "${target[@]}" --message "$marker")
deploy_id=$(jq -er '.deploymentId | strings' <<<"$response")
[[ "$deploy_id" =~ $uuid ]] || { echo "::error::Railway returned an invalid deployment ID."; exit 1; }
echo "Waiting for Railway deployment $deploy_id"
for attempt in $(seq 1 60); do
  if deployments=$(railway deployment list "${target[@]}" --json --limit 20); then
    status=$(jq -r --arg id "$deploy_id" '.[] | select(.id == $id) | .status' <<<"$deployments")
    case "$status" in
      SUCCESS)
        echo "Railway staging deployment $deploy_id reached SUCCESS." | tee -a "$GITHUB_STEP_SUMMARY"
        exit 0
        ;;
      FAILED|CRASHED|REMOVED|REMOVING|SKIPPED|NEEDS_APPROVAL)
        echo "::error::Railway deployment $deploy_id ended in $status."
        exit 1
        ;;
    esac
  fi
  sleep 5
done
echo "::error::Timed out before Railway confirmed deployment $deploy_id. Check the Railway dashboard before retrying."
exit 1
