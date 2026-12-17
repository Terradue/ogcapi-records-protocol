#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if [[ ! -x .venv/bin/python ]]; then
  uv venv --python 3.12 .venv
fi
uv pip install --python .venv/bin/python -e .. -e .
exec .venv/bin/python -m uvicorn ogcapi_records_protocol.main:app \
  --host 127.0.0.1 --port 8091 "$@"
