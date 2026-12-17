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

"""Define catalogue operations and shared landing-page metadata for service providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, final

from pystac import Link

from .models import ConformanceClasses, LandingPage

if TYPE_CHECKING:
    from pystac import Collection, ItemCollection
    from pystac.extensions.ogc_record import OGCRecord

    from .models import Collections


class OGCApiRecordsService(ABC):
    """Provide shared metadata and require adopter-defined catalogue operations.

    The HTTP adapter passes the request base URL as the first argument to
    catalogue operations. It includes any deployment prefix without a trailing
    slash. Providers can use it to construct absolute navigation links.

    Attributes:
        id: Stable catalogue identifier.
        title: Human-readable catalogue title.
        description: Description of the catalogue's contents.
    """

    def __init__(self, id: str, title: str, description: str) -> None:
        """Configure the identity used in the catalogue landing page."""
        self.id = id
        self.title = title
        self.description = description

    @final
    def get_landing_page(self, base_url: str) -> LandingPage:
        """Build metadata and links for the requested catalogue root.

        Args:
            base_url: Absolute catalogue root URL, including any deployment prefix
                without query strings or a trailing slash.
        """
        landing_page = LandingPage(
            id=self.id,
            title=self.title,
            description=self.description,
        )

        landing_page.add_link(Link("self", f"{base_url}/"))
        landing_page.add_link(Link("data", f"{base_url}/collections"))
        landing_page.add_link(Link("conformance", f"{base_url}/conformance"))
        landing_page.add_link(Link("search", f"{base_url}/search"))

        landing_page.conforms_to = self.get_conformance_declaration().conforms_to
        return landing_page

    @abstractmethod
    def get_collections(self, base_url: str) -> Collections:
        """Return the catalogue's collection listing and navigation links.

        Args:
            base_url: Absolute catalogue root URL supplied by the request, including
                any deployment prefix but no trailing slash. Use it for navigation links.
        """

    @abstractmethod
    def describe_collection(self, base_url: str, collection_id: str) -> Collection | None:
        """Return collection metadata, or None if the collection does not exist.

        Args:
            base_url: Absolute catalogue root URL supplied by the request, including
                any deployment prefix but no trailing slash. Use it for navigation links.
            collection_id: Identifier of the requested collection.
        """

    @abstractmethod
    def get_features(
        self,
        base_url: str,
        collection_id: str,
        limit: int | None,
        bbox: list[float] | None,
        datetime: str | None,
    ) -> ItemCollection | None:
        """Return matching items, an empty result, or None for an unavailable resource.

        Args:
            base_url: Absolute catalogue root URL supplied by the request, including
                any deployment prefix but no trailing slash. Use it for navigation links.
            collection_id: Identifier of the collection to search.
            limit: Maximum number of items, or None for the provider default.
            bbox: Spatial bounds, or None to omit spatial filtering.
            datetime: Instant or interval expression, or None to omit time filtering.
        """

    @abstractmethod
    def create_resource(self, collection_id: str, record: OGCRecord) -> OGCRecord:
        """Persist a new record in the requested collection.

        Args:
            collection_id: Identifier of the destination collection.
            record: Record to create.

        Returns:
            The created record, including any metadata supplied by the provider.
        """

    @abstractmethod
    def get_feature(self, base_url: str, collection_id: str, feature_id: str) -> OGCRecord | None:
        """Return an item, or None if it does not exist in the collection.

        Args:
            base_url: Absolute catalogue root URL supplied by the request, including
                any deployment prefix but no trailing slash. Use it for navigation links.
            collection_id: Identifier of the containing collection.
            feature_id: Identifier of the requested item.
        """

    @abstractmethod
    def update_resource(
        self,
        collection_id: str,
        feature_id: str,
        body: dict[str, object],
    ) -> bool:
        """Replace an existing record with the supplied document.

        Args:
            collection_id: Identifier of the containing collection.
            feature_id: Identifier of the record to replace.
            body: Replacement record document.

        Returns:
            True when the record was replaced, or False when it was not found.
        """

    @abstractmethod
    def delete_resource(self, collection_id: str, feature_id: str) -> bool:
        """Remove a record from the requested collection.

        Args:
            collection_id: Identifier of the containing collection.
            feature_id: Identifier of the record to delete.

        Returns:
            True when the record was deleted, or False when it was not found.
        """

    @final
    def get_conformance_declaration(self) -> ConformanceClasses:
        """Return a fresh declaration of the advertised STAC and OGC classes.

        Adopter implementations must fulfill these advertised capabilities.
        """
        return ConformanceClasses(
            conforms_to=["http://www.opengis.net/spec/ogcapi-records-1/1.0/conf/core"]
        )
