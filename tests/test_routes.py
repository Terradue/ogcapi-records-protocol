from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING

import pytest
from fastapi import HTTPException
from pystac import ItemCollection

if TYPE_CHECKING:
    from types import ModuleType
    from unittest.mock import MagicMock

    from fastapi.testclient import TestClient
    from pystac.extensions.ogc_record import OGCRecord


def test_landing_page(client: TestClient, service: MagicMock) -> None:
    response = client.get("/")
    assert response.status_code == HTTPStatus.OK
    assert response.headers["content-type"] == "application/json"
    assert response.json()["id"] == "catalogue"
    assert response.json()["conformsTo"] == service.get_conformance_declaration().conforms_to
    service.get_landing_page.assert_called_once_with("http://testserver")


def test_collections(client: TestClient, service: MagicMock) -> None:
    response = client.get("/collections")
    assert response.status_code == HTTPStatus.OK
    assert response.json()["collections"][0]["id"] == "catalogue"
    assert response.json()["links"][0]["href"] == "http://testserver/collections"
    service.get_collections.assert_called_once_with("http://testserver")


def test_collection(client: TestClient, service: MagicMock) -> None:
    response = client.get("/collections/catalogue")
    assert response.status_code == HTTPStatus.OK
    assert response.json()["id"] == "catalogue"
    service.describe_collection.assert_called_once_with("http://testserver", "catalogue")


def test_conformance(client: TestClient, service: MagicMock) -> None:
    response = client.get("/conformance")
    assert response.status_code == HTTPStatus.OK
    assert response.json() == {"conformsTo": service.get_conformance_declaration().conforms_to}


def test_records_default_query(client: TestClient, service: MagicMock) -> None:
    response = client.get("/collections/catalogue/items")
    assert response.status_code == HTTPStatus.OK
    assert response.headers["content-type"] == "application/geo+json"
    assert response.json()["features"][0]["id"] == "record-1"
    service.get_features.assert_called_once_with("http://testserver", "catalogue", 10, None, None)


@pytest.mark.parametrize("bbox", ["-1,-2,3,4", "-1,-2,-3,4,5,6"])
def test_query_filters_reach_service(client: TestClient, service: MagicMock, bbox: str) -> None:
    response = client.get(
        "/collections/catalogue/items",
        params={"bbox": bbox, "limit": "7", "datetime": "2026-01-01T00:00:00Z/.."},
    )
    assert response.status_code == HTTPStatus.OK
    service.get_features.assert_called_once_with(
        "http://testserver",
        "catalogue",
        7,
        [float(value) for value in bbox.split(",")],
        "2026-01-01T00:00:00Z/..",
    )


def test_repeated_bbox_parameters(client: TestClient, service: MagicMock) -> None:
    response = client.get("/collections/catalogue/items?bbox=-1,-2&bbox=3&bbox=4")
    assert response.status_code == HTTPStatus.OK
    service.get_features.assert_called_once_with(
        "http://testserver", "catalogue", 10, [-1.0, -2.0, 3.0, 4.0], None
    )


@pytest.mark.parametrize(
    "query",
    [
        "limit=0",
        "limit=10001",
        "limit=invalid",
        "bbox=1,2,3",
        "bbox=1,2,3,4,5",
        "bbox=1,2,3,4,5,6,7",
        "bbox=nan,2,3,4",
        "bbox=1,2,inf,4",
        "bbox=a,2,3,4",
    ],
)
def test_invalid_query_does_not_call_service(
    client: TestClient, service: MagicMock, query: str
) -> None:
    response = client.get(f"/collections/catalogue/items?{query}")
    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json()["code"] == "400"
    assert response.headers["content-type"] == "application/problem+json"
    assert "query" in response.json()["description"]
    service.get_features.assert_not_called()


def test_empty_search_is_successful(client: TestClient, service: MagicMock) -> None:
    service.get_features.return_value = ItemCollection([])
    response = client.get("/collections/catalogue/items")
    assert response.status_code == HTTPStatus.OK
    assert response.json()["features"] == []


def test_record_lookup(client: TestClient, service: MagicMock) -> None:
    response = client.get("/collections/catalogue/items/record-1")
    assert response.status_code == HTTPStatus.OK
    assert response.headers["content-type"] == "application/geo+json"
    assert response.json()["id"] == "record-1"
    service.get_feature.assert_called_once_with("http://testserver", "catalogue", "record-1")


def test_create_converts_body_to_record(
    client: TestClient, service: MagicMock, record: OGCRecord
) -> None:
    response = client.post("/collections/catalogue/items", json=record.to_dict())
    assert response.status_code == HTTPStatus.CREATED
    assert response.headers["content-type"] == "application/geo+json"
    assert response.json()["id"] == record.id
    service.create_resource.assert_called_once()
    collection_id, received = service.create_resource.call_args.args
    assert collection_id == "catalogue"
    assert isinstance(received, type(record))
    assert received.to_dict() == record.to_dict()


@pytest.mark.parametrize("body", [{}, [], "record", {"type": "Feature", "id": "bad"}])
def test_create_rejects_invalid_record(
    client: TestClient, service: MagicMock, body: object
) -> None:
    response = client.post("/collections/catalogue/items", json=body)
    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    service.create_resource.assert_not_called()


@pytest.mark.parametrize(
    "method,path,operation",
    [
        ("POST", "/collections/catalogue/items", "create_resource"),
        ("PUT", "/collections/catalogue/items/record-1", "update_resource"),
    ],
)
@pytest.mark.parametrize("body", [b"", b"null"])
def test_writes_require_body(
    client: TestClient, service: MagicMock, method: str, path: str, operation: str, body: bytes
) -> None:
    response = client.request(
        method, path, content=body, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == {"code": "400", "description": "OGC API - Record body required"}
    getattr(service, operation).assert_not_called()


def test_replace_passes_document_and_returns_no_content(
    client: TestClient, service: MagicMock
) -> None:
    body = {"id": "record-1", "properties": {"title": "Updated"}}
    response = client.put("/collections/catalogue/items/record-1", json=body)
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert response.content == b""
    service.update_resource.assert_called_once_with("catalogue", "record-1", body)


def test_delete_returns_no_content(client: TestClient, service: MagicMock) -> None:
    response = client.delete("/collections/catalogue/items/record-1")
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert response.content == b""
    service.delete_resource.assert_called_once_with("catalogue", "record-1")


@pytest.mark.parametrize(
    "method,path,operation",
    [
        ("GET", "/", "get_landing_page"),
        ("GET", "/collections/catalogue", "describe_collection"),
        ("GET", "/collections/catalogue/items", "get_features"),
        ("GET", "/collections/catalogue/items/record-1", "get_feature"),
        ("PUT", "/collections/catalogue/items/record-1", "update_resource"),
        ("DELETE", "/collections/catalogue/items/record-1", "delete_resource"),
    ],
)
def test_missing_resource_returns_404(
    client: TestClient, service: MagicMock, method: str, path: str, operation: str
) -> None:
    getattr(service, operation).return_value = None if method == "GET" else False
    response = client.request(method, path, json={})
    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json()["code"] == "404"
    assert response.json()["description"]


@pytest.mark.parametrize(
    "method,path,operation",
    [
        ("GET", "/", "get_landing_page"),
        ("GET", "/collections", "get_collections"),
        ("GET", "/conformance", "get_conformance_declaration"),
        ("GET", "/collections/catalogue", "describe_collection"),
        ("GET", "/collections/catalogue/items", "get_features"),
        ("GET", "/collections/catalogue/items/record-1", "get_feature"),
        ("POST", "/collections/catalogue/items", "create_resource"),
        ("PUT", "/collections/catalogue/items/record-1", "update_resource"),
        ("DELETE", "/collections/catalogue/items/record-1", "delete_resource"),
    ],
)
def test_service_failure_returns_500(
    client: TestClient,
    service: MagicMock,
    record: OGCRecord,
    method: str,
    path: str,
    operation: str,
) -> None:
    getattr(service, operation).side_effect = RuntimeError("Backend unavailable")
    response = client.request(method, path, json=record.to_dict())
    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR
    assert response.json()["code"] == "500"
    assert "Backend unavailable" in response.json()["description"]


def test_unknown_route_uses_error_envelope(client: TestClient) -> None:
    response = client.get("/nonexistent")
    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {"code": "404", "description": "Not Found"}


def test_unexpected_dependency_failure_is_generic(client: TestClient, api: ModuleType) -> None:
    def fail() -> None:
        raise RuntimeError("private diagnostic")

    api.app.dependency_overrides[api.ogcapi_records_service] = fail
    response = client.get("/collections")
    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR
    assert response.json() == {"code": "500", "description": "Internal Server Error"}


def test_http_exception_preserves_headers(client: TestClient, api: ModuleType) -> None:
    def unauthorized() -> None:
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    api.app.dependency_overrides[api.ogcapi_records_service] = unauthorized
    response = client.get("/collections")
    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json() == {"code": "401", "description": "Authentication required"}


def test_runtime_openapi_is_available(client: TestClient) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == HTTPStatus.OK
    assert "/collections" in response.json()["paths"]
