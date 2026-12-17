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

# OGC API - Records - Protocol

Expose an existing catalogue through a FastAPI HTTP adapter while keeping data
access and persistence in your own Python service. The adapter supplies routes,
request parsing, response serialization, and HTTP error handling. Your installed
provider implements `OGCApiRecordsService` and maps your backend's metadata to
PySTAC collections and OGC records.

No database is bundled. Providers can connect to a database, search index, files,
or a remote catalogue without changing the route module.

![Architecture](./diagrams/architecture.svg)

## Start here

- [Run and validate the demo](how-to/validate-demo.md): explore a SQLite provider and check its OpenAPI contract.
- [Build your first provider](tutorials/first-steps.md): implement and exercise an empty catalogue.
- [Install](how-to/install.md): prepare the protocol, provider, and ASGI server.
- [Register a service factory](how-to/register-service.md): configure provider discovery.
- [Run with Uvicorn](how-to/deploy-uvicorn.md): start the HTTP adapter.
- [Service reference](reference/api.md): check signatures, routes, and response semantics.
- [Architecture](explanation/architecture.md): understand the provider boundary.

## Current scope

The adapter defines catalogue and collection discovery, record listing and lookup,
and record creation, replacement, and deletion. The inherited conformance method
advertises OGC API - Records Part 1 Core. The project description also mentions
Part 3, but the current route module has no PATCH, harvest, or catalogue-wide search
endpoint. See [implementation limitations](reference/api.md#implementation-limitations)
before deploying this revision.

There is no package-specific CLI. Run the ASGI application with
`python -m uvicorn ogcapi_records_protocol.main:app` after installing a provider.
