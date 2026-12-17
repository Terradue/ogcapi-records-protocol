"""Load the real HTTP adapter with an isolated, replaceable service provider."""

from __future__ import annotations

import importlib
import sys
from typing import TYPE_CHECKING
from unittest.mock import MagicMock, create_autospec, patch

import pytest
from fastapi.testclient import TestClient
from pystac import Collection, Extent, ItemCollection, Link, SpatialExtent, TemporalExtent
from pystac.extensions.ogc_record import OGCRecord

from ogcapi_records_protocol.models import Collections, ConformanceClasses
from ogcapi_records_protocol.ogcapi_records_service import OGCApiRecordsService

if TYPE_CHECKING:
    from collections.abc import Iterator
    from types import ModuleType


@pytest.fixture
def record() -> OGCRecord:
    return OGCRecord.from_dict(
        {"type": "Feature", "id": "record-1", "geometry": None, "properties": {}, "links": []}
    )


@pytest.fixture
def collection() -> Collection:
    return Collection(
        id="catalogue",
        description="Test collection",
        extent=Extent(SpatialExtent([-180, -90, 180, 90]), TemporalExtent([None, None])),
    )


@pytest.fixture
def service(record: OGCRecord, collection: Collection) -> MagicMock:
    provider: MagicMock = create_autospec(OGCApiRecordsService, instance=True)
    provider.id = "catalogue"
    provider.title = "Test catalogue"
    provider.description = "Test records"
    provider.get_conformance_declaration.return_value = ConformanceClasses(
        conforms_to=["http://www.opengis.net/spec/ogcapi-records-1/1.0/conf/core"]
    )
    provider.get_landing_page.return_value = OGCApiRecordsService.get_landing_page(
        provider, "http://testserver"
    )
    provider.get_collections.return_value = Collections(
        collections=[collection], links=[Link("self", "http://testserver/collections")]
    )
    provider.describe_collection.return_value = collection
    provider.get_features.return_value = ItemCollection([record])
    provider.get_feature.return_value = record
    provider.create_resource.return_value = record
    provider.update_resource.return_value = True
    provider.delete_resource.return_value = True
    provider.reset_mock()
    return provider


@pytest.fixture
def api(service: MagicMock) -> Iterator[ModuleType]:
    """Import routes normally while replacing only installed-provider discovery."""
    module_name = "ogcapi_records_protocol.main"
    previous = sys.modules.pop(module_name, None)
    with patch(
        "ogcapi_records_protocol.plugin_loader.load_dependency", return_value=lambda: service
    ):
        module = importlib.import_module(module_name)
    try:
        yield module
    finally:
        sys.modules.pop(module_name, None)
        if previous is not None:
            sys.modules[module_name] = previous


@pytest.fixture
def client(api: ModuleType) -> Iterator[TestClient]:
    with TestClient(api.app, raise_server_exceptions=False) as test_client:
        yield test_client
