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

"""Serve a small, persistent SQLite catalogue with spatial and temporal filtering."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime as DateTime
from functools import cache
from importlib.resources import files
from pathlib import Path
from urllib.parse import quote

from pystac import Collection, Extent, ItemCollection, Link, SpatialExtent, TemporalExtent
from pystac.extensions.ogc_record import OGCRecord

from ogcapi_records_protocol.models import Collections
from ogcapi_records_protocol.ogcapi_records_service import OGCApiRecordsService

COLLECTION_ID = "observations"


def _time_bounds(expression: str) -> tuple[DateTime | None, DateTime | None]:
    """Parse an inclusive instant or interval with optional open bounds.

    Raises:
        ValueError: If bounds are malformed, timezone-naive, reversed, or both open.
    """
    start, separator, end = expression.partition("/")
    if not separator:
        end = start
    lower = None if start == ".." else DateTime.fromisoformat(start.replace("Z", "+00:00"))
    upper = None if end == ".." else DateTime.fromisoformat(end.replace("Z", "+00:00"))
    if lower is None and upper is None:
        raise ValueError("At least one datetime bound is required")
    if any(bound is not None and bound.tzinfo is None for bound in (lower, upper)):
        raise ValueError("Datetime bounds must include a timezone")
    if lower is not None and upper is not None and lower > upper:
        raise ValueError("Datetime bounds are reversed")
    return lower, upper


def _matches_bbox(record: OGCRecord, bounds: list[float]) -> bool:
    """Test XY overlap, splitting query bounds at the antimeridian when needed."""
    if record.bbox is None:
        return False
    dimensions = len(bounds) // 2
    west, south, east, north = bounds[0], bounds[1], bounds[dimensions], bounds[dimensions + 1]
    record_dimensions = len(record.bbox) // 2
    left, bottom = record.bbox[:2]
    right, top = record.bbox[record_dimensions : record_dimensions + 2]
    longitude_matches = right >= west and left <= east
    if west > east:
        longitude_matches = right >= west or left <= east
    return longitude_matches and top >= south and bottom <= north


def _matches_time(record: OGCRecord, bounds: tuple[DateTime | None, DateTime | None]) -> bool:
    instant = record.datetime
    if instant is None:
        return False
    lower, upper = bounds
    return (lower is None or instant >= lower) and (upper is None or instant <= upper)


class DemoService(OGCApiRecordsService):
    """Persist demonstration records in SQLite, opening a connection per operation.

    Records are seeded once when the database is initialized. Writes survive
    service recreation. This demo exposes only the ``observations`` collection.
    """

    def __init__(self, database: Path) -> None:
        """Create the database and seed synthetic records on its first use.

        Args:
            database: Writable SQLite file; parent directories are created as needed.
        """
        super().__init__(
            "records-demo", "OGC Records demo", "Synthetic observations stored in SQLite"
        )
        database.parent.mkdir(parents=True, exist_ok=True)
        self._database = database
        with closing(sqlite3.connect(database)) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                "CREATE TABLE IF NOT EXISTS records (id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
            )
            if connection.execute("PRAGMA user_version").fetchone()[0] == 0:
                documents = json.loads(files(__package__).joinpath("records.json").read_text())
                for document in documents:
                    record = OGCRecord.from_dict(document)
                    connection.execute(
                        "INSERT INTO records VALUES (?, ?)",
                        (record.id, json.dumps(record.to_dict())),
                    )
                connection.execute("PRAGMA user_version = 1")

    def get_collections(self, base_url: str) -> Collections:
        """Return the demonstration collection and absolute navigation links."""
        collection = self.describe_collection(base_url, COLLECTION_ID)
        return Collections(
            collections=[collection] if collection is not None else [],
            links=[Link("self", f"{base_url}/collections"), Link("root", f"{base_url}/")],
        )

    def describe_collection(self, base_url: str, collection_id: str) -> Collection | None:
        """Describe the worldwide collection, or return None for an unknown ID."""
        if collection_id != COLLECTION_ID:
            return None
        collection = Collection(
            id=COLLECTION_ID,
            title="Synthetic observations",
            description="Three seeded city observations plus user-created records",
            extent=Extent(SpatialExtent([-180, -90, 180, 90]), TemporalExtent([None, None])),
            license="CC0-1.0",
        )
        collection.add_link(Link("self", f"{base_url}/collections/{COLLECTION_ID}"))
        collection.add_link(
            Link(
                "items",
                f"{base_url}/collections/{COLLECTION_ID}/items",
                media_type="application/geo+json",
            )
        )
        return collection

    def get_features(
        self,
        base_url: str,
        collection_id: str,
        limit: int | None,
        bbox: list[float] | None,
        datetime: str | None,
    ) -> ItemCollection | None:
        """Return ID-sorted matching records, limiting results without pagination.

        Spatial filtering uses XY bounds, ignoring elevation. Temporal filtering
        uses each record's datetime instant and inclusive bounds.

        Raises:
            ValueError: If a datetime filter is malformed.
        """
        if collection_id != COLLECTION_ID:
            return None
        bounds = _time_bounds(datetime) if datetime is not None else None
        with closing(sqlite3.connect(self._database)) as connection:
            rows = connection.execute("SELECT payload FROM records ORDER BY id").fetchall()
        records = [OGCRecord.from_dict(json.loads(row[0])) for row in rows]
        if bbox is not None:
            records = [record for record in records if _matches_bbox(record, bbox)]
        if bounds is not None:
            records = [record for record in records if _matches_time(record, bounds)]
        selected = records[: limit if limit is not None else 10]
        for record in selected:
            self._add_links(record, base_url)
        return ItemCollection(
            selected, extra_fields={"numberMatched": len(records), "numberReturned": len(selected)}
        )

    def get_feature(self, base_url: str, collection_id: str, feature_id: str) -> OGCRecord | None:
        """Read an independent record with navigation links, or None if absent."""
        if collection_id != COLLECTION_ID:
            return None
        with closing(sqlite3.connect(self._database)) as connection:
            row = connection.execute(
                "SELECT payload FROM records WHERE id = ?", (feature_id,)
            ).fetchone()
        if row is None:
            return None
        record = OGCRecord.from_dict(json.loads(row[0]))
        self._add_links(record, base_url)
        return record

    def create_resource(self, collection_id: str, record: OGCRecord) -> OGCRecord:
        """Persist a new record without overwriting an existing identifier.

        Raises:
            LookupError: If the collection does not exist.
            sqlite3.IntegrityError: If the identifier already exists.
        """
        if collection_id != COLLECTION_ID:
            raise LookupError(f"Unknown collection: {collection_id}")
        with closing(sqlite3.connect(self._database)) as connection, connection:
            connection.execute(
                "INSERT INTO records VALUES (?, ?)", (record.id, json.dumps(record.to_dict()))
            )
        return record.clone()

    def update_resource(self, collection_id: str, feature_id: str, body: dict[str, object]) -> bool:
        """Replace an existing record, returning False for unknown resources.

        Raises:
            ValueError: If the replacement record's ID differs from the path ID.
        """
        if collection_id != COLLECTION_ID:
            return False
        record = OGCRecord.from_dict(body)
        if record.id != feature_id:
            raise ValueError("Replacement ID must match the path ID")
        with closing(sqlite3.connect(self._database)) as connection, connection:
            result = connection.execute(
                "UPDATE records SET payload = ? WHERE id = ?",
                (json.dumps(record.to_dict()), feature_id),
            )
            return result.rowcount > 0

    def delete_resource(self, collection_id: str, feature_id: str) -> bool:
        """Delete an existing record, returning False if it does not exist."""
        if collection_id != COLLECTION_ID:
            return False
        with closing(sqlite3.connect(self._database)) as connection, connection:
            result = connection.execute("DELETE FROM records WHERE id = ?", (feature_id,))
            return result.rowcount > 0

    def _add_links(self, record: OGCRecord, base_url: str) -> None:
        record.set_self_href(
            f"{base_url}/collections/{COLLECTION_ID}/items/{quote(record.id, safe='')}"
        )
        record.add_link(Link("collection", f"{base_url}/collections/{COLLECTION_ID}"))


@cache
def get_service() -> DemoService:
    """Supply the shared demo service using RECORDS_DEMO_DB or demo/data/records.sqlite."""
    default = Path(__file__).resolve().parents[1] / "data" / "records.sqlite"
    return DemoService(Path(os.environ.get("RECORDS_DEMO_DB", str(default))))
