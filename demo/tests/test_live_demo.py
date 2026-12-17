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

"""Validate the real plugin and HTTP server using an isolated, temporary database."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from typing import TYPE_CHECKING

import pytest
import requests
from ogcapi_records_demo.validate import validate_demo

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path


@pytest.fixture
def server_url(tmp_path: Path) -> Iterator[str]:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        listener.listen()
        base_url = f"http://127.0.0.1:{port}"
        with (tmp_path / "server.log").open("w+") as log:
            process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "ogcapi_records_protocol.main:app",
                    "--fd",
                    str(listener.fileno()),
                ],
                pass_fds=(listener.fileno(),),
                env={**os.environ, "RECORDS_DEMO_DB": str(tmp_path / "records.sqlite")},
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            try:
                _wait_for_server(base_url, process)
                yield base_url
            finally:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


def _wait_for_server(base_url: str, process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if process.poll() is not None:
            pytest.fail("Demo server exited before becoming ready")
        try:
            response = requests.get(base_url + "/collections", timeout=0.5)
        except requests.RequestException:
            time.sleep(0.1)
        else:
            if response.status_code == requests.codes.ok:
                return
            pytest.fail(f"Demo startup returned {response.status_code}: {response.text}")
    pytest.fail("Demo did not become ready within 15 seconds")


def test_demo_validates_original_openapi(server_url: str) -> None:
    from pathlib import Path

    schema = Path(__file__).resolve().parents[2] / "openapi" / "ogcapi-features.yaml"
    expected_exchanges = 31
    assert validate_demo(server_url, schema) == expected_exchanges
    response = requests.get(server_url + "/openapi.json", timeout=5)
    assert response.status_code == requests.codes.ok
    assert "/collections" in response.json()["paths"]
