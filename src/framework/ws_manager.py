"""
WebSocket Connection Manager
=============================
Handles realtime bidirectional communication between the game server
and connected clients (desktop index.html, mobile.html, admin panels).

Message Protocol (Client → Server):
    { "type": "action", "action": "move north" }
    { "type": "ping" }

Message Protocol (Server → Client):
    { "type": "state_update", "state": {...} }
    { "type": "action_result", "message": "...", "state": {...} }
    { "type": "party_banter", "character": "...", "text": "..." }
    { "type": "audio_play", "url": "/audio/..." }
    { "type": "image_update", "url": "/artifacts/..." }
    { "type": "generating_visuals" }
    { "type": "pong" }
    { "type": "error", "message": "..." }
"""

import asyncio
import json
import logging
from typing import Callable, Coroutine, Dict, Optional
from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages active WebSocket connections and routes incoming messages
    to registered handlers.
    """
    def __init__(self):
        self.active_connections: list[WebSocket] = []
        self._handlers: Dict[str, Callable[..., Coroutine]] = {}

    # ---- Connection Lifecycle ----

    async def connect(self, websocket: WebSocket):
        """Accept and register a new WebSocket connection."""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WS client connected. Total: {len(self.active_connections)}")

    async def disconnect(self, websocket: WebSocket):
        """Close and remove a disconnected WebSocket."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        try:
            await websocket.close()
        except Exception:
            pass  # Already closed or broken — safe to ignore
        logger.info(f"WS client disconnected. Total: {len(self.active_connections)}")

    # ---- Message Handlers ----

    def on(self, message_type: str, handler: Callable[..., Coroutine]):
        """
        Register an async handler for a specific incoming message type.

        Usage:
            ws_manager.on("action", handle_player_action)
        """
        self._handlers[message_type] = handler

    async def handle_message(self, websocket: WebSocket, raw: str):
        """
        Parse and route an incoming WebSocket message to the
        appropriate registered handler.
        """
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            await self.send_error(websocket, "Malformed JSON")
            return

        msg_type = data.get("type")
        if not msg_type:
            await self.send_error(websocket, "Missing 'type' field")
            return

        # Built-in: ping/pong
        if msg_type == "ping":
            await websocket.send_json({"type": "pong"})
            return

        handler = self._handlers.get(msg_type)
        if handler:
            try:
                await handler(websocket, data)
            except Exception as e:
                logger.error(f"WS handler error for '{msg_type}': {e}")
                await self.send_error(websocket, f"Server error processing '{msg_type}'")
        else:
            await self.send_error(websocket, f"Unknown message type: {msg_type}")

    # ---- Sending Utilities ----

    async def send_json(self, websocket: WebSocket, message: dict):
        """Send a JSON message to a single client."""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"WS send error: {e}")

    async def send_error(self, websocket: WebSocket, message: str):
        """Send an error message to a single client."""
        await self.send_json(websocket, {"type": "error", "message": message})

    async def broadcast(self, message: dict, timeout: float = 5.0):
        """Broadcast a message to ALL connected clients with a per-client timeout."""
        disconnected = []
        for connection in list(self.active_connections):  # iterate over copy
            try:
                await asyncio.wait_for(connection.send_json(message), timeout=timeout)
            except (asyncio.TimeoutError, Exception) as e:
                logger.warning(f"WS broadcast error: {e}")
                disconnected.append(connection)
        # Clean up broken connections
        for conn in disconnected:
            await self.disconnect(conn)

    @property
    def client_count(self) -> int:
        return len(self.active_connections)


# Singleton instance
ws_manager = ConnectionManager()
