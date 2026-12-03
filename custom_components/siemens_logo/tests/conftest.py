"""Testumgebung: simulierte LOGO! (snap7-Server) auf localhost:1102."""

import pytest
from snap7.server import Server
from snap7.type import SrvArea

PORT = 1102


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def logo_memory():
    """Der VM-Speicher (DB1) der simulierten LOGO!."""
    memory = bytearray(2000)
    server = Server()
    server.register_area(SrvArea.DB, 1, memory)
    server.start(tcp_port=PORT)
    yield memory
    server.stop()
    server.destroy()
