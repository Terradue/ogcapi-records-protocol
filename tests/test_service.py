from __future__ import annotations

from typing import TYPE_CHECKING

from ogcapi_records_protocol.models import Collections, ConformanceClasses
from ogcapi_records_protocol.ogcapi_records_service import OGCApiRecordsService

if TYPE_CHECKING:
    from unittest.mock import MagicMock

    from pystac import Collection


def test_initialization_and_landing_page_preserve_identity_and_prefix(service: MagicMock) -> None:
    OGCApiRecordsService.__init__(service, "example", "Example catalogue", "Example description")
    landing = OGCApiRecordsService.get_landing_page(service, "https://example.test/api")
    document = landing.to_dict()
    assert document["id"] == "example"
    assert document["title"] == "Example catalogue"
    assert document["description"] == "Example description"
    assert {link["rel"]: link["href"] for link in document["links"]} == {
        "self": "https://example.test/api/",
        "root": "https://example.test/api/",
        "data": "https://example.test/api/collections",
        "conformance": "https://example.test/api/conformance",
        "search": "https://example.test/api/search",
    }
    assert document["conformsTo"] == service.get_conformance_declaration().conforms_to


def test_conformance_returns_independent_declarations(service: MagicMock) -> None:
    first = OGCApiRecordsService.get_conformance_declaration(service)
    first.conforms_to.append("https://example.test/custom")
    second = OGCApiRecordsService.get_conformance_declaration(service)
    assert second.conforms_to == ["http://www.opengis.net/spec/ogcapi-records-1/1.0/conf/core"]
    assert second.model_dump(by_alias=True) == {"conformsTo": second.conforms_to}


def test_collections_serialize_pystac_objects(service: MagicMock, collection: Collection) -> None:
    listing = service.get_collections("http://testserver")
    assert isinstance(listing, Collections)
    assert listing.model_dump(mode="json") == {
        "collections": [collection.to_dict()],
        "links": [{"rel": "self", "href": "http://testserver/collections"}],
    }


def test_conformance_accepts_schema_alias() -> None:
    declaration = ConformanceClasses.model_validate({"conformsTo": ["https://example.test/core"]})
    assert declaration.conforms_to == ["https://example.test/core"]
