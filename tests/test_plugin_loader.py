from __future__ import annotations

from importlib.metadata import EntryPoint, EntryPoints
from unittest.mock import patch

import pytest

from ogcapi_records_protocol.plugin_loader import load_dependency


def test_loads_callable_without_invoking_it() -> None:
    entry = EntryPoint(name="ogcapi_records_service", value="builtins:dict", group="ogcapi.service")
    with patch(
        "ogcapi_records_protocol.plugin_loader.entry_points", return_value=EntryPoints([entry])
    ) as lookup:
        provider = load_dependency("ogcapi_records_service")
    assert provider is dict
    lookup.assert_called_once_with(group="ogcapi.service", name="ogcapi_records_service")


@pytest.mark.parametrize("count", [0, 2])
def test_rejects_missing_or_ambiguous_providers(count: int) -> None:
    entries = EntryPoints(
        [EntryPoint(name="records", value="builtins:dict", group="ogcapi.service")] * count
    )
    message = "Missing required dependency" if count == 0 else "Multiple implementations found"
    with (
        patch("ogcapi_records_protocol.plugin_loader.entry_points", return_value=entries),
        pytest.raises(RuntimeError, match=message),
    ):
        load_dependency("records")


def test_rejects_non_callable_provider() -> None:
    entry = EntryPoint(name="records", value="builtins:None", group="ogcapi.service")
    with (
        patch(
            "ogcapi_records_protocol.plugin_loader.entry_points", return_value=EntryPoints([entry])
        ),
        pytest.raises(RuntimeError, match="Dependency is not callable"),
    ):
        load_dependency("records")


def test_preserves_provider_import_failure() -> None:
    entry = EntryPoint(
        name="records", value="nonexistent_records_provider:factory", group="ogcapi.service"
    )
    with (
        patch(
            "ogcapi_records_protocol.plugin_loader.entry_points", return_value=EntryPoints([entry])
        ),
        pytest.raises(ModuleNotFoundError, match="nonexistent_records_provider"),
    ):
        load_dependency("records")
