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

# Run with Uvicorn

Install the protocol, Uvicorn, and exactly one registered provider in the same
Python environment. Review the current
[implementation limitations](../reference/api.md#implementation-limitations):
this revision has response-model declarations that can prevent startup even when
provider registration is correct.

The ASGI application target is:

```bash
python -m uvicorn ogcapi_records_protocol.main:app --host 127.0.0.1 --port 8000
```

For local development, add `--reload`. To accept connections outside the host,
choose the appropriate listening address for your deployment, such as
`--host 0.0.0.0`.

Once the adapter starts, inspect `/docs` for interactive documentation and
`/openapi.json` for the runtime API description. Exercise collection discovery:

```bash
curl -i http://127.0.0.1:8000/collections
curl -i http://127.0.0.1:8000/conformance
curl -i http://127.0.0.1:8000/collections/missing
```

## Provider lifecycle and proxies

The factory is a FastAPI dependency, not an application-wide singleton. A factory
that constructs a new in-memory store on each request will lose changes between
requests. Providers must arrange persistence and resource cleanup themselves.
Each server worker is a separate process, so process-local state is not shared
between workers.

Retrieval methods receive the request's base URL without a trailing slash.
Configure your ASGI deployment's root path and trusted proxy handling to reflect
the externally visible URL when constructing links behind a proxy. The protocol
does not supply authentication, authorization, or backend connection configuration;
these belong to the deployment and provider.
