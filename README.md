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

[![PyPI - Version](https://img.shields.io/pypi/v/ogcapi-records-protocol.svg)](https://pypi.org/project/ogcapi-records-protocol)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/ogcapi-records-protocol.svg)](https://pypi.org/project/ogcapi-records-protocol)
[![GitHub Actions Workflow Status](https://img.shields.io/github/actions/workflow/status/terradue/ogcapi-records-protocol/package.yaml?branch=develop&event=push&label=build&logo=githubactions)](https://github.com/terradue/ogcapi-records-protocol/actions/workflows/package.yaml?query=branch%3Adevelop)
[![Code coverage](https://img.shields.io/codecov/c/github/terradue/ogcapi-records-protocol/develop?logo=codecov)](https://app.codecov.io/gh/terradue/ogcapi-records-protocol/tree/develop)

A Python FastAPI HTTP adapter for OGC API - Records - Part 1: Core  + Part 3: Create, Replace, Update, Delete, Harvest.

## Project conventions

This project is templated a Hatch-based Python package with:

- Apache-2.0 license
- Keep a Changelog-compatible `CHANGELOG.md`
- Diátaxis documentation under `docs/`
- top-level `mkdocs.yaml`
- Taskfile integration with `Terradue/taskfile-utils`
- GitHub Actions CI

## Documentation

Read the [project documentation](https://terradue.github.io/ogcapi-records-protocol/)
or start with the [provider tutorial](docs/tutorials/first-steps.md) in this checkout.

## Contribute

Submit a [Github issue](/issues) if you have comments or suggestions.

### Local quality checks

Install [Hatch](https://hatch.pypa.io/) and [Taskfiles](https://taskfile.dev/docs/guide) then install the Git hook:

```console
task quality:pre-commit:install
```

Every commit runs Ruff (including the configured McCabe complexity limit),
Ruff formatting, strict mypy checks, and the pytest suite.

Run the complete hook explicitly with:

```console
task quality:pre-commit:run
```

Run the unit and HTTP adapter tests with branch coverage on Python 3.12:

```console
hatch run +py=3.12 test:test-cov
```

Use `hatch run test:test-cov` to run the configured Python 3.11–3.15 matrix.
Coverage measures production code and must reach 95%. The suite tests provider
discovery, service metadata, serialization, and HTTP success and failure paths
using an isolated mock backend; no external catalogue is required.

## License

[![Apache License, Version 2.0](https://img.shields.io/badge/license-Apache%20License%202.0-blue)](https://www.apache.org/licenses/LICENSE-2.0)

## Runnable validation demo

The [SQLite demo](demo/README.md) implements a persistent provider and validates
31 live HTTP exchanges against `openapi/ogcapi-features.yaml`:

```console
bash demo/start.sh
# In another terminal:
bash demo/validate.sh
```
