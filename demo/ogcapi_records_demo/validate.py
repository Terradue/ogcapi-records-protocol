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

"""Validate live demo exchanges against the supplied OpenAPI file and CRUD semantics."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import uuid4

import requests
import yaml
from openapi_core import Config, OpenAPI
from openapi_core.contrib.requests import RequestsOpenAPIRequest, RequestsOpenAPIResponse
from openapi_core.exceptions import OpenAPIError
from pystac.extensions.ogc_record import OGCRecord

if TYPE_CHECKING:
    from collections.abc import Mapping


class ContractClient:
    """Send HTTP requests, checking their inputs and outputs against one contract.

    Only the OpenAPI server URL is adapted for the selected deployment. Paths,
    response codes, media types, schemas, and external references are unchanged.
    """

    def __init__(self, base_url: str, schema: Path, session: requests.Session) -> None:
        """Load and validate the specification, resolving its external references.

        Args:
            base_url: URL of a running demo, including any deployment prefix.
            schema: Authoritative OpenAPI YAML file; remote references need network access.
            session: HTTP session used for the entire validation run.
        """
        self.base_url = base_url.rstrip("/")
        document = yaml.safe_load(schema.read_text())
        document["servers"] = [{"url": self.base_url}]
        self.contract = OpenAPI.from_dict(
            document,
            base_uri=schema.resolve().as_uri(),
            config=Config(
                extra_media_type_deserializers={
                    "application/geo+json": json.loads,
                    "application/problem+json": json.loads,
                }
            ),
        )
        self.session = session
        self.checked = 0

    def check(
        self,
        method: str,
        path: str,
        expected_status: int,
        body: Mapping[str, object] | None = None,
    ) -> requests.Response:
        """Validate and send a request, then validate the status and response body.

        Raises:
            OpenAPIError: If a request or response violates the supplied contract.
            AssertionError: If the server returns an unexpected status code.
            requests.RequestException: If the server cannot be reached.
        """
        prepared = self.session.prepare_request(
            requests.Request(method, self.base_url + path, json=body)
        )
        request = RequestsOpenAPIRequest(prepared)
        self.contract.validate_request(request)
        response = self.session.send(prepared, timeout=15, allow_redirects=False)
        self.validate_response(request, response, expected_status)
        return response

    def validate_response(
        self,
        request: RequestsOpenAPIRequest,
        response: requests.Response,
        expected_status: int,
    ) -> None:
        """Require the expected status and the contract's response headers and schema."""
        if response.status_code != expected_status:
            raise AssertionError(
                f"{request.method.upper()} {request.path}: expected {expected_status}, got {response.status_code}: {response.text}"
            )
        self.contract.validate_response(request, RequestsOpenAPIResponse(response))
        self.checked += 1
        print(f"PASS {request.method.upper()} {request.path} -> {response.status_code}")

    def invalid_query(self, query: str) -> None:
        """Verify schema rejection and the API's documented invalid-parameter response."""
        prepared = self.session.prepare_request(
            requests.Request("GET", f"{self.base_url}/collections/observations/items?{query}")
        )
        request = RequestsOpenAPIRequest(prepared)
        try:
            self.contract.validate_request(request)
        except OpenAPIError:
            pass
        else:
            raise AssertionError(f"Invalid query unexpectedly accepted by the contract: {query}")
        response = self.session.send(prepared, timeout=15, allow_redirects=False)
        self.validate_response(request, response, 400)


def _expect_ids(response: requests.Response, expected: set[str]) -> None:
    received = {feature["id"] for feature in response.json()["features"]}
    if received != expected:
        raise AssertionError(f"Expected record IDs {expected}, received {received}")


def _check_reads(client: ContractClient) -> None:
    """Exercise discovery, lookup, limits, and inclusive spatial/temporal filters."""
    client.check("GET", "/", 200)
    client.check("GET", "/conformance", 200)
    client.check("GET", "/collections", 200)
    client.check("GET", "/collections/observations", 200)
    client.check("GET", "/collections/observations/items/rome", 200)
    _expect_ids(
        client.check("GET", "/collections/observations/items", 200), {"london", "rome", "tokyo"}
    )
    _expect_ids(client.check("GET", "/collections/observations/items?limit=1", 200), {"london"})
    _expect_ids(
        client.check("GET", "/collections/observations/items?bbox=10,40,15,45", 200), {"rome"}
    )
    _expect_ids(
        client.check("GET", "/collections/observations/items?bbox=10,40,0,15,45,100", 200), {"rome"}
    )
    _expect_ids(client.check("GET", "/collections/observations/items?bbox=0,0,1,1", 200), set())
    _expect_ids(
        client.check("GET", "/collections/observations/items?bbox=130,-90,-170,90", 200), {"tokyo"}
    )
    _expect_ids(
        client.check("GET", "/collections/observations/items?datetime=2026-01-15T12:00:00Z", 200),
        {"rome"},
    )
    _expect_ids(
        client.check(
            "GET", "/collections/observations/items?datetime=../2026-02-15T12:00:00Z", 200
        ),
        {"london", "rome"},
    )
    _expect_ids(
        client.check(
            "GET", "/collections/observations/items?datetime=2026-03-01T00:00:00Z/..", 200
        ),
        {"tokyo"},
    )
    _expect_ids(
        client.check(
            "GET",
            "/collections/observations/items?bbox=-10,40,20,60&datetime=2026-02-01T00:00:00Z/2026-02-28T23:59:59Z",
            200,
        ),
        {"london"},
    )


def _check_writes(client: ContractClient) -> None:
    """Create, retrieve, replace, and delete a uniquely identified temporary record."""
    response = client.check("GET", "/collections/observations/items/rome", 200)
    record = OGCRecord.from_dict(response.json())
    # from_dict preserves the record identifier independently of PySTAC's id.
    document = record.to_dict()
    document["id"] = f"validation-{uuid4().hex}"
    document["links"] = []
    path = f"/collections/observations/items/{document['id']}"
    try:
        client.check("POST", "/collections/observations/items", 201, document)
        client.check("POST", "/collections/observations/items", 500, document)
        created = client.check("GET", path, 200)
        if created.json()["id"] != document["id"]:
            raise AssertionError("Creation did not preserve the record ID")
        replacement = OGCRecord.from_dict(document)
        replacement.properties["title"] = "Replaced during validation"
        client.check("PUT", path, 204, replacement.to_dict())
        updated = client.check("GET", path, 200)
        if updated.json()["properties"]["title"] != "Replaced during validation":
            raise AssertionError("Replacement was not persisted")
        client.check("DELETE", path, 204)
        client.check("GET", path, 404)
        client.check("DELETE", path, 404)
        client.check("PUT", path, 404, replacement.to_dict())
    finally:
        # Clean up even if a response was rejected after the server persisted it.
        response = client.session.delete(client.base_url + path, timeout=15)
        if response.status_code not in (204, 404):
            raise AssertionError(f"Could not clean up temporary record: {response.status_code}")


def validate_demo(base_url: str, schema: Path) -> int:
    """Validate all nine operations plus filtering, missing resources, and invalid queries.

    Writes only a unique temporary record and removes it on exit. The demo must
    contain its original three seed records before validation starts.

    Returns:
        Number of request/response exchanges successfully checked.
    """
    with requests.Session() as session:
        client = ContractClient(base_url, schema, session)
        _check_reads(client)
        _check_writes(client)
        client.check("GET", "/collections/missing", 404)
        client.check("GET", "/collections/missing/items", 404)
        client.check("GET", "/collections/missing/items/rome", 404)
        client.invalid_query("limit=0")
        client.invalid_query("limit=10001")
        client.invalid_query("bbox=1,2,3")
        print(f"Validated {client.checked} exchanges against {schema}")
        return client.checked


def main() -> None:
    """Run validation from the command line, exiting unsuccessfully on any mismatch."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8091")
    parser.add_argument(
        "--schema",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "openapi" / "ogcapi-features.yaml",
    )
    arguments = parser.parse_args()
    try:
        validate_demo(arguments.base_url, arguments.schema)
    except (OpenAPIError, requests.RequestException, AssertionError, ValueError, OSError) as error:
        parser.exit(1, f"FAIL: {error}\n")


if __name__ == "__main__":
    main()
