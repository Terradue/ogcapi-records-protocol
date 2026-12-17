<!--
Copyright 2026 Terradue

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# Build your first provider

This tutorial implements an empty catalogue with all seven abstract operations.
It demonstrates provider packaging and discovery without a database. Writes are
intentionally unavailable; this is an integration example, not a conformant
production catalogue. You can exercise the provider independently of the current
[HTTP startup limitations](../reference/api.md#implementation-limitations).

## 1. Create a provider project

In a separate directory, create:

```text
my-records/
├── pyproject.toml
└── src/
    └── my_records/
        ├── __init__.py
        └── provider.py
```

Leave `__init__.py` empty. Use this `pyproject.toml`:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "my-records"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["ogcapi-records-protocol"]

[project.entry-points."ogcapi.service"]
ogcapi_records_service = "my_records.provider:create_service"

[tool.hatch.build.targets.wheel]
packages = ["src/my_records"]
```

## 2. Implement the service

Put this in `src/my_records/provider.py`:

```python
from pystac import Collection, ItemCollection
from pystac.extensions.ogc_record import OGCRecord

from ogcapi_records_protocol.models import Collections
from ogcapi_records_protocol.ogcapi_records_service import OGCApiRecordsService


class EmptyCatalogueService(OGCApiRecordsService):
    """Expose an empty catalogue to demonstrate provider integration."""

    def get_collections(self, base_url: str) -> Collections:
        """Return an empty collection listing."""
        return Collections(collections=[], links=[])

    def describe_collection(self, base_url: str, collection_id: str) -> Collection | None:
        """Report that the collection does not exist."""
        return None

    def get_features(
        self,
        base_url: str,
        collection_id: str,
        limit: int | None,
        bbox: list[float] | None,
        datetime: str | None,
    ) -> ItemCollection | None:
        """Report that the collection to search does not exist."""
        return None

    def get_feature(
        self, base_url: str, collection_id: str, feature_id: str
    ) -> OGCRecord | None:
        """Report that the record does not exist."""
        return None

    def create_resource(self, collection_id: str, record: OGCRecord) -> OGCRecord:
        """Reject creation because the demonstration has no writable collections.

        Raises:
            NotImplementedError: Always; this example has no persistent backend.
        """
        raise NotImplementedError("The empty example does not support creation")

    def update_resource(
        self, collection_id: str, feature_id: str, body: dict[str, object]
    ) -> bool:
        """Report that there is no record to replace."""
        return False

    def delete_resource(self, collection_id: str, feature_id: str) -> bool:
        """Report that there is no record to delete."""
        return False


def create_service() -> OGCApiRecordsService:
    """Supply the demonstration catalogue to the HTTP adapter."""
    return EmptyCatalogueService(
        id="empty-catalogue",
        title="Empty catalogue",
        description="An empty provider integration example",
    )
```

The inherited methods supply landing-page metadata and the conformance declaration.
For a real collection with no matches, return `ItemCollection([])` rather than
`None`: the latter maps to 404. Creation failures in this example map to 500;
implement persistence before exposing write operations to clients.

## 3. Install and exercise the provider

From `my-records/`:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e . uvicorn
```

Run this Python snippet in that environment:

```python
from my_records.provider import create_service
from ogcapi_records_protocol.plugin_loader import load_dependency

service = create_service()
assert service.get_collections("http://localhost:8000").collections == []
assert service.describe_collection("http://localhost:8000", "missing") is None
assert service.delete_resource("missing", "record") is False
assert load_dependency("ogcapi_records_service") is create_service
print(service.get_conformance_declaration().model_dump(by_alias=True))
```

Expect a `conformsTo` list containing the OGC Records Part 1 Core URI. The discovery
assertion verifies installed entry-point metadata without importing the route module.

## 4. Connect the HTTP adapter

The server target is:

```bash
python -m uvicorn ogcapi_records_protocol.main:app --host 127.0.0.1 --port 8000
```

This revision has invalid response-model declarations that can prevent startup;
see the [reference](../reference/api.md#implementation-limitations). Once those are
resolved, the example should return an empty listing from `GET /collections`,
a declaration from `GET /conformance`, and 404 for missing collections and records.
See [Run with Uvicorn](../how-to/deploy-uvicorn.md) for deployment details.

## 5. Connect your backend

Replace the empty operations with backend access and metadata mapping. Implement
filter interpretation, collection and record lookup, and persistent create,
replace, and delete operations. Keep method signatures compatible with the
[service contract](../reference/api.md). Your factory should obtain a configured
service with a lifecycle suitable for your backend; the adapter does not provide
a shared store or connection manager.
