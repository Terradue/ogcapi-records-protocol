# Run and validate the demo

A complete provider for the existing FastAPI adapter, inspired by the STAC
protocol demo. It uses three synthetic city observations and SQLite, so there is
no data download or external database to operate. All seven abstract service
methods are implemented, including persistent creation, replacement, and deletion.

## Start and explore

Requirements: Python 3.12 and `uv`. Run from the repository root:

```bash
bash demo/start.sh
```

This creates `demo/.venv`, installs the local protocol and demo, registers
`ogcapi.service:ogcapi_records_service`, and serves on `http://127.0.0.1:8091`.
The script forwards Uvicorn arguments, for example `--port 8000`. Only one provider
with this entry-point name should be installed in this environment.

```bash
bash demo/examples.sh
# An alternate address:
bash demo/examples.sh http://127.0.0.1:8000
```

Interactive documentation is at `/docs`; `/openapi.json` is the runtime FastAPI
description. The contract check below deliberately uses the repository YAML,
not that generated runtime description.

## Validate against the OpenAPI contract

With the server running, use another terminal:

```bash
bash demo/validate.sh
# An alternate address:
bash demo/validate.sh --base-url http://127.0.0.1:8000
```

The validator loads **`openapi/ogcapi-features.yaml` directly**, validates the
specification, and resolves its external references. Network access to the
referenced schemas is required. References point to upstream `master`, so an
upstream change can change the validation result; a stale bundled file is never
silently substituted. You can explicitly pass another contract with `--schema`.

Only `servers` is remapped in memory to the selected demo URL. Paths, parameters,
status codes, media types, schemas, and references are not rewritten. OpenAPI-core
validates each normal request before sending it and each response after receipt.
GeoJSON and problem JSON are decoded as JSON before schema validation.

The runner checks **31 exchanges**, covering all nine declared operations:

- Landing page, conformance, collection listing and description, record listing and lookup.
- Result limits, 2D and 3D bounding-box inputs, antimeridian crossing, empty results,
  datetime instants, open/closed intervals, and combined filters.
- Create, retrieve, replace, retrieve the replacement, delete, and confirm absence.
- Duplicate creation (the current protocol maps this provider exception to 500),
  unknown collections/records, and repeated deletion/replacement of a missing record.
- Invalid query values: the schema must reject the input, and the server's 400
  response must match the documented error response.

Any mismatch stops the run and returns a nonzero exit status. CRUD validation
uses a unique temporary ID and cleans it up in `finally`. It never edits the
three seed records. Run against a fresh demo database: the expected query results
assume those seeds are present and no additional records have been added.

Passing demonstrates these JSON exchanges and behaviors against this example
contract; it is not an OGC conformance certification or an exhaustive fuzz test.
The YAML describes OGC Features core/transactions, not the entire OGC Records
standard. HTML negotiation, PATCH, harvest, and pagination are not implemented.

## Automated demo checks

After installation:

```bash
uv pip install --python demo/.venv/bin/python -e './demo[test]'
demo/.venv/bin/python -m pytest demo/tests -q
```

The tests cover filtering, missing resources, persistence across service instances,
rejection of duplicate IDs, and deletion surviving restart. Validator tests prove
that malformed bodies, wrong media types, and wrong status codes fail. A live test
starts Uvicorn on an OS-assigned local socket with a temporary database, runs all
31 contract exchanges, and shuts it down. It does not depend on a manually running
server. The live test uses POSIX file-descriptor inheritance, matching these Bash
scripts. Contract tests need network access for external schema references.

Protocol tests remain available through `hatch run test:test-cov`. To check the
additional demo code with the repository's tools:

```bash
hatch run dev:format-check src tests demo/ogcapi_records_demo demo/tests
hatch run dev:lint-check src tests demo/ogcapi_records_demo demo/tests
hatch run dev:typecheck --python-executable demo/.venv/bin/python src tests demo/ogcapi_records_demo demo/tests
hatch run dev:security src demo/ogcapi_records_demo
```

## Data and provider behavior

To start with a fresh database at a path that does not already exist:

```bash
RECORDS_DEMO_DB=/tmp/records-demo-fresh.sqlite bash demo/start.sh
```

The default database is `demo/data/records.sqlite`, excluded from Git. Set
`RECORDS_DEMO_DB` to an absolute path to select another database before starting
the server. A new database is seeded once; subsequent starts preserve edits and
deletions. To obtain a fresh demo, select a new database path. SQLite transactions
protect writes and every operation closes its connection. Multiple server workers
can share the same database file.

The `observations` collection contains `rome`, `london`, and `tokyo`. Results are
sorted by ID. Limits apply after filtering; `numberMatched` and `numberReturned`
are included. Spatial filtering uses record bounding boxes and ignores elevation
in six-value query boxes. Temporal filtering uses each record's datetime instant
with inclusive, timezone-aware bounds. Records without a bbox/datetime do not
match the respective filters. This small provider scans stored records in Python;
it is not intended as a large-catalogue query engine.

POST accepts a GeoJSON record with an ID and never overwrites an existing record.
PUT requires the body ID to match the URL ID. Missing records return the service
contract's `None`/`False` values. Backend exceptions currently map to 500, including
duplicate creation, invalid replacement data, and invalid datetime expressions.
No authentication is provided; the startup script binds to localhost by default.
