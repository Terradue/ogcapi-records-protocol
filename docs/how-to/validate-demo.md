# Validate the protocol with the demo

The repository's `demo/` directory contains a complete SQLite-backed provider,
three synthetic observations, startup/example scripts, and an OpenAPI contract
validator. It requires Python 3.12 and `uv`.

From the repository root:

```bash
bash demo/start.sh
```

In another terminal:

```bash
bash demo/validate.sh
```

The runner checks 31 live exchanges against `openapi/ogcapi-features.yaml`, covering
all nine operations, filtering, persistent CRUD behavior, missing resources,
backend failure, and invalid query responses. It resolves the YAML's external
references, so schema validation needs network access. Only the server address
is changed in memory. An invalid request/response or incorrect behavior makes the
command exit unsuccessfully.

CRUD checks create and clean up a unique temporary record. Query expectations use
the three original seeds; validate a fresh database. Choose a new database path
with `RECORDS_DEMO_DB` if an existing demo has been modified.

Run the isolated demo tests, including a temporary real server:

```bash
uv pip install --python demo/.venv/bin/python -e './demo[test]'
demo/.venv/bin/python -m pytest demo/tests -q
```

See the [demo README](https://github.com/Terradue/ogcapi-records-protocol/blob/main/demo/README.md)
for installation, data semantics, validation scope, and development checks.
