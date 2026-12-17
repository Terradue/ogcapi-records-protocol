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

# Run commands

This package does not define a console-script entry point or a `cli` module.
Use Python and your ASGI server instead:

```bash
python -c 'from ogcapi_records_protocol import __version__; print(__version__)'
python -m uvicorn ogcapi_records_protocol.main:app --host 127.0.0.1 --port 8000
```

The server command requires an installed provider. See
[registration](register-service.md) and [deployment](deploy-uvicorn.md).
