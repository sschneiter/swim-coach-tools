#!/usr/bin/env bash
# Deploy the current git version to Cloudflare, then confirm the live site runs it.
#
#   npm run deploy        (runs the tests first, then this script)
#
# - Refuses to deploy changes that aren't committed, and deploys only from main
#   (set ALLOW_BRANCH=1 to deploy another branch on purpose).
# - Bakes the git version into the container (app/VERSION, reported on /health) and tells
#   the worker which version was deployed (APP_VERSION), so a container still running an
#   older image is restarted on the first request.
# - Labels the Cloudflare version with the git version, so "does git match Cloudflare?"
#   is answered by `curl https://heatsheethelper.com/health`.
# - Waits until the live site reports the new version; ends with PASS or FAIL.
#
# Roll back: npx wrangler rollback <version-id>   (ids: npx wrangler deployments list)

set -euo pipefail
cd "$(dirname "$0")"

if ! git diff --quiet HEAD -- .; then
  echo "FAIL: there are uncommitted changes in backend/. Commit them first."
  exit 1
fi
branch=$(git rev-parse --abbrev-ref HEAD)
if [ "$branch" != "main" ] && [ "${ALLOW_BRANCH:-}" != "1" ]; then
  echo "FAIL: on branch '$branch'. Deploy from main, or set ALLOW_BRANCH=1."
  exit 1
fi
sha=$(git rev-parse --short HEAD)
subject=$(git log -1 --format=%s)

echo "$sha" > app/VERSION
trap 'rm -f app/VERSION' EXIT

echo "== Deploying $branch $sha: $subject"
npx wrangler deploy --var "APP_VERSION:$sha" --tag "git-$sha" --message "$branch $sha: $subject"

echo "== Waiting for the live site to report version $sha"
for i in $(seq 1 36); do
  live=$(curl -s -m 60 https://heatsheethelper.com/health || true)
  if grep -q "\"version\":\"$sha\"" <<<"$live"; then
    echo "   live: $live"
    echo "PASS: heatsheethelper.com is running $sha."
    exit 0
  fi
  echo "   not yet ($live)"
  sleep 5
done
echo "FAIL: the live site did not report $sha within 3 minutes."
exit 1
