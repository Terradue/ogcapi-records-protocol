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

# Install

Use Python 3.11 or later. Install the protocol, your provider package, and an ASGI
server in the same environment.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install ogcapi-records-protocol uvicorn
```

Then install your provider from its project directory:

```bash
python -m pip install -e .
```

The protocol depends on FastAPI, PySTAC, and `pystac-ext-ogc-record`. Uvicorn is a
separate server dependency. Installation alone does not register a catalogue;
follow the [provider tutorial](../tutorials/first-steps.md) to create one.

## Install the protocol from source

```bash
git clone https://github.com/Terradue/ogcapi-records-protocol.git
cd ogcapi-records-protocol
python -m pip install -e .
```

Check the installed version without importing the HTTP application:

```bash
python -c 'from ogcapi_records_protocol import __version__; print(__version__)'
```

## Build these docs

From the protocol checkout, install the documentation tools and build locally:

```bash
python -m pip install mkdocs 'mkdocstrings[python]' pymdown-extensions
python -m mkdocs build --strict
python -m mkdocs serve
```

The Python reference uses static source inspection; building it does not require
a registered provider. The repository's documentation workflow pins its build
tool versions. For code changes, run the Hatch checks documented in the repository
README.
