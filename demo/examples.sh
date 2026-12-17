#!/usr/bin/env bash
set -euo pipefail
base=${1:-http://127.0.0.1:8091}
base=${base%/}
for path in / /conformance /collections /collections/observations /collections/observations/items /collections/observations/items/rome; do
  curl --fail-with-body --silent --show-error "$base$path"
  printf '\n'
done
curl --fail-with-body --silent --show-error --get "$base/collections/observations/items" \
  --data-urlencode 'bbox=10,40,15,45' --data-urlencode 'limit=1'
printf '\n'
