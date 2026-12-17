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

# Register a service factory

Implement all seven abstract methods of `OGCApiRecordsService`. Export a callable
that returns your implementation; the [tutorial](../tutorials/first-steps.md)
contains a complete example.

Add this entry point to your **provider package's** `pyproject.toml`:

```toml
[project.entry-points."ogcapi.service"]
ogcapi_records_service = "my_records.provider:create_service"
```

| Value | Meaning |
| --- | --- |
| `ogcapi.service` | Entry-point group read by the loader. |
| `ogcapi_records_service` | Required name for the provider serving all routes. |
| `my_records.provider` | Importable module in your installed distribution. |
| `create_service` | Callable factory, written without parentheses. |

Install the provider in the server's environment, reinstall after changing entry
points, and restart the server. Adding source files to `PYTHONPATH` alone does not
register entry-point metadata.

```bash
python -m pip install -e .
```

Inspect discovery independently of route registration:

```python
from importlib.metadata import entry_points

for entry in entry_points(group="ogcapi.service", name="ogcapi_records_service"):
    print(entry.name, entry.value)
```

There must be exactly one match. On application import, the loader imports that
entry and verifies that it is callable. FastAPI invokes the callable as a dependency
for requests; the loader does not instantiate a global service or check its return
type. Keep backend state and connection lifetimes explicit in your provider.

## Diagnose startup failures

| Error | Action |
| --- | --- |
| `Missing required dependency` | Install the provider and check the exact group and name. |
| `Multiple implementations found` | Use an environment with exactly one matching provider registration. |
| `Dependency is not callable` | Point the entry at a factory or callable class rather than a service instance. |
| Import error from the provider | Check its module path and dependencies in the server environment. |
| Abstract class cannot be instantiated | Implement all seven abstract operations. |

Registration errors differ from the current adapter's
[response-model limitations](../reference/api.md#implementation-limitations).
