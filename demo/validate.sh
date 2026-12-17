#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if [[ ! -x .venv/bin/python ]]; then
  echo "Run bash demo/start.sh first to install the demo environment." >&2
  exit 1
fi
exec .venv/bin/python -m ogcapi_records_demo.validate \
  --schema ../openapi/ogcapi-features.yaml "$@"
