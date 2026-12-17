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

# Architecture: the HTTP adapter and service port

`OGCApiRecordsService` separates catalogue operations from HTTP delivery. The
FastAPI adapter depends on this abstract service contract; an installed provider
supplies the implementation. Providers can map existing metadata into the contract
without adopting a particular database.

![Architecture](../diagrams/architecture.svg)

## Responsibilities

| Component | Responsibility |
| --- | --- |
| HTTP adapter | Parse inputs, call the provider, serialize results, and map errors to HTTP. |
| Service port | Declare seven abstract catalogue operations and two shared metadata methods. |
| Provider | Apply filters, look up records, construct result links, and persist changes. |
| Factory | Supply a configured service with the resource lifetime appropriate to the backend. |

The port uses PySTAC `Collection` and `ItemCollection`, the extension's `OGCRecord`,
and this package's response models. It is an OGC-facing integration contract,
not a storage abstraction. Provider methods receive ordinary Python arguments
and do not need FastAPI requests or responses.

Read operations receive a base URL for links. Write operations receive collection
and record identifiers plus their payloads. Creation uses an `OGCRecord`; replacement
currently receives a dictionary. The [reference](../reference/api.md) records these
differences rather than assuming both operations use the same representation.

## Runtime composition

Importing `main` loads the unique `ogcapi_records_service` callable from the
`ogcapi.service` entry-point group. FastAPI uses it as a dependency. Provider
selection is determined by the installed environment, not by an environment
variable or a CLI option.

The inherited landing-page method constructs catalogue links and includes the
conformance declaration. The inherited conformance method advertises Part 1 Core.
Both are marked `final`; concrete providers implement the other seven methods.
Declaring conformance does not test a backend's behavior.

## Schemas and generated artifacts

The repository stores OpenAPI inputs under `openapi/`. `task generate_openapi`
builds the bundled HTML reference; `task generate_fastapi` generates API artifacts.
Generation can overwrite application files, so it is a maintainer operation,
not a provider registration step. Schema-defined model changes belong in their
source schema and configured generator workflow.

The checked-in OpenAPI example and runtime application have diverged. Use the
route and service tables in the reference to understand this revision, and use
runtime `/openapi.json` to inspect a successfully started deployment. The bundled
HTML is an upstream specification example, not a guarantee of implemented routes.
