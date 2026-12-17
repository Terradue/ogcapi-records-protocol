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

from __future__ import annotations

import sqlite3
from typing import TYPE_CHECKING

import pytest
from ogcapi_records_demo.service import DemoService

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def catalogue(tmp_path: Path) -> DemoService:
    return DemoService(tmp_path / "records.sqlite")


def test_seeded_reads_and_unknown_collection(catalogue: DemoService) -> None:
    assert catalogue.get_collections("http://test").collections[0].id == "observations"
    assert catalogue.describe_collection("http://test", "missing") is None
    assert catalogue.get_features("http://test", "missing", 10, None, None) is None
    assert catalogue.get_feature("http://test", "missing", "rome") is None
    assert catalogue.get_feature("http://test", "observations", "missing") is None
    records = catalogue.get_features("http://test", "observations", None, None, None)
    assert records is not None
    assert [record.id for record in records] == ["london", "rome", "tokyo"]


@pytest.mark.parametrize(
    "bbox,expected",
    [
        ([10, 40, 15, 45], ["rome"]),
        ([10, 40, 0, 15, 45, 100], ["rome"]),
        ([130, -90, -170, 90], ["tokyo"]),
        ([0, 0, 1, 1], []),
    ],
)
def test_spatial_filters(catalogue: DemoService, bbox: list[float], expected: list[str]) -> None:
    records = catalogue.get_features("http://test", "observations", 10, bbox, None)
    assert records is not None
    assert [record.id for record in records] == expected


@pytest.mark.parametrize(
    "expression,expected",
    [
        ("2026-01-15T12:00:00Z", ["rome"]),
        ("../2026-02-15T12:00:00Z", ["london", "rome"]),
        ("2026-03-01T00:00:00Z/..", ["tokyo"]),
    ],
)
def test_temporal_filters(catalogue: DemoService, expression: str, expected: list[str]) -> None:
    records = catalogue.get_features("http://test", "observations", 10, None, expression)
    assert records is not None
    assert [record.id for record in records] == expected


@pytest.mark.parametrize(
    "expression", ["bad", "../..", "2026-01-01", "2026-03-01T00:00:00Z/2026-01-01T00:00:00Z"]
)
def test_invalid_datetime_is_rejected(catalogue: DemoService, expression: str) -> None:
    with pytest.raises(ValueError):
        catalogue.get_features("http://test", "observations", 10, None, expression)


def test_writes_persist_and_deleted_seed_is_not_restored(tmp_path: Path) -> None:
    database = tmp_path / "records.sqlite"
    catalogue = DemoService(database)
    record = catalogue.get_feature("http://test", "observations", "rome")
    assert record is not None
    assert catalogue.delete_resource("observations", "rome")
    recreated = DemoService(database)
    assert recreated.get_feature("http://test", "observations", "rome") is None
    recreated.create_resource("observations", record)
    record.properties["title"] = "Updated"
    assert recreated.update_resource("observations", "rome", record.to_dict())
    persisted = catalogue.get_feature("http://test", "observations", "rome")
    assert persisted is not None
    assert persisted.properties["title"] == "Updated"
    with pytest.raises(sqlite3.IntegrityError):
        catalogue.create_resource("observations", record)
    with pytest.raises(LookupError):
        catalogue.create_resource("missing", record)
    with pytest.raises(ValueError, match="ID"):
        catalogue.update_resource("observations", "other", record.to_dict())
    assert not catalogue.update_resource("missing", "rome", record.to_dict())
    assert not catalogue.delete_resource("missing", "rome")
    assert not catalogue.delete_resource("observations", "missing")
