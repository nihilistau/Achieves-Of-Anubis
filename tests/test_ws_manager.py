"""
Tests for the upgraded WebSocket ConnectionManager.
====================================================
Verifies message routing, handler registration, error handling,
and malformed message rejection.
"""

import pytest
import json
from unittest.mock import AsyncMock, MagicMock, patch

from framework.ws_manager import ConnectionManager


class FakeWebSocket:
    """Minimal mock of FastAPI's WebSocket for unit tests."""
    def __init__(self):
        self.accepted = False
        self.sent_messages = []
        self.closed = False

    async def accept(self):
        self.accepted = True

    async def send_json(self, data: dict):
        self.sent_messages.append(data)

    async def receive_text(self) -> str:
        return ""

    async def close(self):
        self.closed = True


@pytest.fixture
def manager():
    return ConnectionManager()


@pytest.fixture
def fake_ws():
    return FakeWebSocket()


# --- Connection Lifecycle ---

@pytest.mark.asyncio
async def test_connect_adds_client(manager, fake_ws):
    await manager.connect(fake_ws)
    assert fake_ws in manager.active_connections
    assert fake_ws.accepted
    assert manager.client_count == 1


@pytest.mark.asyncio
async def test_disconnect_removes_client(manager, fake_ws):
    await manager.connect(fake_ws)
    await manager.disconnect(fake_ws)
    assert fake_ws not in manager.active_connections
    assert manager.client_count == 0


@pytest.mark.asyncio
async def test_disconnect_idempotent(manager, fake_ws):
    """Disconnecting a non-connected WS should not raise."""
    await manager.disconnect(fake_ws)
    assert manager.client_count == 0


# --- Message Routing ---

@pytest.mark.asyncio
async def test_ping_pong(manager, fake_ws):
    await manager.connect(fake_ws)
    await manager.handle_message(fake_ws, json.dumps({"type": "ping"}))
    assert any(m.get("type") == "pong" for m in fake_ws.sent_messages)


@pytest.mark.asyncio
async def test_registered_handler_called(manager, fake_ws):
    """Verify that registered handlers are invoked with correct args."""
    handler = AsyncMock()
    manager.on("action", handler)
    
    await manager.connect(fake_ws)
    payload = {"type": "action", "action": "move north"}
    await manager.handle_message(fake_ws, json.dumps(payload))
    
    handler.assert_called_once_with(fake_ws, payload)


@pytest.mark.asyncio
async def test_unknown_type_sends_error(manager, fake_ws):
    await manager.connect(fake_ws)
    await manager.handle_message(fake_ws, json.dumps({"type": "nonexistent"}))
    assert any("Unknown message type" in m.get("message", "") for m in fake_ws.sent_messages)


@pytest.mark.asyncio
async def test_malformed_json_sends_error(manager, fake_ws):
    await manager.connect(fake_ws)
    await manager.handle_message(fake_ws, "not valid json!!!")
    assert any("Malformed JSON" in m.get("message", "") for m in fake_ws.sent_messages)


@pytest.mark.asyncio
async def test_missing_type_field_sends_error(manager, fake_ws):
    await manager.connect(fake_ws)
    await manager.handle_message(fake_ws, json.dumps({"action": "move north"}))
    assert any("Missing 'type' field" in m.get("message", "") for m in fake_ws.sent_messages)


# --- Broadcasting ---

@pytest.mark.asyncio
async def test_broadcast_reaches_all_clients(manager):
    ws1 = FakeWebSocket()
    ws2 = FakeWebSocket()
    await manager.connect(ws1)
    await manager.connect(ws2)
    
    await manager.broadcast({"type": "state_update", "state": {}})
    
    assert len(ws1.sent_messages) == 1
    assert len(ws2.sent_messages) == 1
    assert ws1.sent_messages[0]["type"] == "state_update"


@pytest.mark.asyncio
async def test_broadcast_cleans_broken_connections(manager):
    """Broken connections should be removed during broadcast."""
    good_ws = FakeWebSocket()
    bad_ws = FakeWebSocket()
    
    # Make bad_ws throw on send
    async def fail_send(data):
        raise ConnectionError("Client gone")
    bad_ws.send_json = fail_send
    
    await manager.connect(good_ws)
    await manager.connect(bad_ws)
    assert manager.client_count == 2
    
    await manager.broadcast({"type": "test"})
    
    assert manager.client_count == 1
    assert good_ws in manager.active_connections
    assert bad_ws not in manager.active_connections


# --- Handler Error Resilience ---

@pytest.mark.asyncio
async def test_handler_error_sends_error_message(manager, fake_ws):
    """If a handler throws, the client should get an error message."""
    async def bad_handler(ws, data):
        raise ValueError("Something went wrong")
    
    manager.on("boom", bad_handler)
    await manager.connect(fake_ws)
    await manager.handle_message(fake_ws, json.dumps({"type": "boom"}))
    
    assert any("Server error" in m.get("message", "") for m in fake_ws.sent_messages)
