# Copyright 2026 Terradue
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Exercise the validator with real HTTP response adapters and the authoritative YAML.

These tests resolve the schema's external references and therefore need network access.
"""

from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
import requests
from ogcapi_records_demo.validate import ContractClient
from openapi_core.contrib.requests import RequestsOpenAPIRequest
from openapi_core.exceptions import OpenAPIError
from urllib3 import HTTPResponse

if TYPE_CHECKING:
    from collections.abc import Iterator


@pytest.fixture
def contract() -> Iterator[ContractClient]:
    schema = Path(__file__).resolve().parents[2] / "openapi" / "ogcapi-features.yaml"
    with requests.Session() as session:
        yield ContractClient("http://test", schema, session)


def test_valid_conformance_response(contract: ContractClient) -> None:
    request = RequestsOpenAPIRequest(requests.Request("GET", "http://test/conformance"))
    response = requests.Response()
    response.status_code = 200
    response.headers["Content-Type"] = "application/json"
    response.raw = HTTPResponse(
        body=BytesIO(json.dumps({"conformsTo": []}).encode()), preload_content=False
    )
    contract.validate_response(request, response, 200)


@pytest.mark.parametrize(
    "body,media_type,status",
    [
        ({}, "application/json", 200),
        ({"conformsTo": "invalid"}, "application/json", 200),
        ({"conformsTo": []}, "application/octet-stream", 200),
        ({"conformsTo": []}, "application/json", 201),
    ],
)
def test_rejects_contract_violations(
    contract: ContractClient,
    body: dict[str, object],
    media_type: str,
    status: int,
) -> None:
    request = RequestsOpenAPIRequest(requests.Request("GET", "http://test/conformance"))
    response = requests.Response()
    response.status_code = status
    response.headers["Content-Type"] = media_type
    response.raw = HTTPResponse(body=BytesIO(json.dumps(body).encode()), preload_content=False)
    with pytest.raises((OpenAPIError, AssertionError)):
        contract.validate_response(request, response, 200)
