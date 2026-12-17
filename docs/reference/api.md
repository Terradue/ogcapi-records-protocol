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

# Service and HTTP reference

## Provider contract

Subclass `ogcapi_records_protocol.ogcapi_records_service.OGCApiRecordsService`.
The constructor takes `id`, `title`, and `description`. Implement these seven methods:

| Method | Return value and semantics |
| --- | --- |
| `get_collections(base_url)` | `Collections` containing collection objects and navigation links. |
| `describe_collection(base_url, collection_id)` | PySTAC `Collection`, or `None` for a missing collection. |
| `get_features(base_url, collection_id, limit, bbox, datetime)` | `ItemCollection`; an empty collection means success with no matches, `None` produces 404. |
| `get_feature(base_url, collection_id, feature_id)` | `OGCRecord`, or `None` for a missing record. |
| `create_resource(collection_id, record)` | Persist and return an `OGCRecord`. |
| `update_resource(collection_id, feature_id, body)` | Replace from a `dict[str, object]`; return `True` on success or `False` when not found. |
| `delete_resource(collection_id, feature_id)` | Delete the record; return `True` on success or `False` when not found. |

`base_url` is the incoming request's base URL with any deployment prefix and no
trailing slash. The provider owns result links and backend query execution.
The shared `get_landing_page(base_url)` and `get_conformance_declaration()` methods
are marked `final`. The conformance declaration contains
`http://www.opengis.net/spec/ogcapi-records-1/1.0/conf/core`.

## Routes defined by the adapter

| Method and path | Service operation | Success |
| --- | --- | --- |
| `GET /` | `get_landing_page` | 200 catalogue JSON |
| `GET /conformance` | `get_conformance_declaration` | 200 conformance JSON |
| `GET /collections` | `get_collections` | 200 collections JSON |
| `GET /collections/{collectionId}` | `describe_collection` | 200 collection JSON |
| `GET /collections/{collectionId}/items` | `get_features` | 200 GeoJSON FeatureCollection |
| `GET /collections/{collectionId}/items/{featureId}` | `get_feature` | 200 GeoJSON record |
| `POST /collections/{collectionId}/items` | `create_resource` | 201 GeoJSON record |
| `PUT /collections/{collectionId}/items/{featureId}` | `update_resource` | 204, no body |
| `DELETE /collections/{collectionId}/items/{featureId}` | `delete_resource` | 204, no body |

Record responses use `application/geo+json`. Other data responses use
`application/json`. Route definitions are subject to the startup limitations below.

## Query and body handling

- `limit` defaults to 10; supplied HTTP values must be between 1 and 10000.
  The service signature also accepts `None` for a provider default.
- `bbox` accepts comma-separated or repeated query values. The adapter requires
  four or six finite numbers. It does not check coordinate ordering or ranges.
- `datetime` is forwarded as a string or `None`; interpretation and validation
  are the provider's responsibility in this revision.
- POST converts an object through `OGCRecord.from_dict()` before calling the
  provider. This conversion is not full validation against the OGC Records schema.
- PUT forwards a dictionary without converting it into an `OGCRecord`.
- Missing or null POST/PUT bodies produce 400. Request validation failures,
  including record parsing failures, produce 422.

## Errors

Missing records or collections produce 404 using the optional/boolean return
values above. Exceptions caught by route handlers become 500; their descriptions
currently include the provider exception text. The generic uncaught-exception
handler returns an internal-server-error description. Error bodies contain string
`code` and `description` fields.

An empty `ItemCollection` is a successful query response, not a missing resource.
Raising a FastAPI exception inside a provider does not bypass the route's broad
exception handler; use the documented return values for ordinary missing resources.

## Implementation limitations

- The landing route declares the PySTAC-derived `LandingPage` as a FastAPI
  response model. It has no Pydantic schema adapter, which can prevent route registration.
- PUT, DELETE, and conformance response declarations reference Python's built-in
  `Exception` rather than the package's error model, another invalid response-model type.
- The inherited landing page includes a `/search` link, but no such route is defined.
- No PATCH, harvest, queryables, or CQL2 filter routes are implemented here.

These are limitations of the current application, not provider-registration
requirements. The bundled [OpenAPI HTML](openapi.html) describes an upstream example
and is not synchronized with every runtime customization.

## Python service class

::: ogcapi_records_protocol.ogcapi_records_service.OGCApiRecordsService

## Provider discovery

::: ogcapi_records_protocol.plugin_loader.load_dependency
