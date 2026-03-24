"""
Session Store — Persistent Memory Layer
========================================

SQLite-backed conversation history and agent interaction log.
This is the "memory" of the entire system. Every agent interaction,
every user message, every tool call gets recorded here.

Architecture Role:
    Frontend → FastAPI → SessionStore → SQLite
    Agents → AgentLogger → SessionStore (async flush)

Tables:
    - chat_history: User ↔ Agent conversation turns
    - agent_events: Internal agent-to-agent interactions (for Admin Panel)
    - definitions:  Tagged object/concept definitions (for the Librarian)
"""

import sqlite3
import json
import os
import time
from typing import List, Dict, Optional
from dataclasses import dataclass


# ==========================================================================
# Section 1: Configuration
# ==========================================================================

DB_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data")
DB_PATH = os.path.join(DB_DIR, "session.db")


# ==========================================================================
# Section 2: Data Models
# ==========================================================================

@dataclass
class ChatMessage:
    """A single turn in a conversation."""
    session_id: str
    role: str           # "user", "assistant", "system"
    content: str
    agent_name: str = ""
    timestamp: float = 0.0


@dataclass
class AgentEvent:
    """A recorded agent interaction (thought, action, decision)."""
    agent_name: str
    event_type: str     # "thought", "action", "decision", "error"
    content: str
    context: str = ""   # JSON string of metadata
    timestamp: float = 0.0


@dataclass
class Definition:
    """A tagged object/concept definition."""
    name: str
    description: str
    tags: str           # Comma-separated
    category: str = "object"  # "object", "location", "concept", "character"
    timestamp: float = 0.0


# ==========================================================================
# Section 3: Database Initialization
# ==========================================================================

def _get_connection() -> sqlite3.Connection:
    """Create a connection with WAL mode for concurrent read/write safety."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """Create all tables if they don't exist. Safe to call repeatedly."""
    with _get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id  TEXT NOT NULL,
                role        TEXT NOT NULL,
                content     TEXT NOT NULL,
                agent_name  TEXT DEFAULT '',
                timestamp   REAL DEFAULT (strftime('%s','now'))
            );

            CREATE TABLE IF NOT EXISTS agent_events (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_name  TEXT NOT NULL,
                event_type  TEXT NOT NULL,
                content     TEXT NOT NULL,
                context     TEXT DEFAULT '{}',
                timestamp   REAL DEFAULT (strftime('%s','now'))
            );

            CREATE TABLE IF NOT EXISTS definitions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL,
                tags        TEXT DEFAULT '',
                category    TEXT DEFAULT 'object',
                timestamp   REAL DEFAULT (strftime('%s','now'))
            );

            CREATE INDEX IF NOT EXISTS idx_chat_session
                ON chat_history(session_id, timestamp);

            CREATE INDEX IF NOT EXISTS idx_events_agent
                ON agent_events(agent_name, timestamp);

            CREATE INDEX IF NOT EXISTS idx_defs_tags
                ON definitions(tags);
        """)


# Run on import — safe because CREATE IF NOT EXISTS is idempotent
init_db()


# ==========================================================================
# Section 4: Chat History Operations
# ==========================================================================

def save_message(session_id: str, role: str, content: str, agent_name: str = ""):
    """Record a single chat turn."""
    with _get_connection() as conn:
        conn.execute(
            "INSERT INTO chat_history (session_id, role, content, agent_name) VALUES (?, ?, ?, ?)",
            (session_id, role, content, agent_name)
        )


def get_history(session_id: str, limit: int = 20) -> List[Dict]:
    """
    Retrieve the last `limit` messages for a session, in chronological order.
    Returns dicts compatible with the OpenAI messages format.
    """
    with _get_connection() as conn:
        cursor = conn.execute(
            "SELECT role, content FROM chat_history "
            "WHERE session_id = ? ORDER BY timestamp DESC LIMIT ?",
            (session_id, limit)
        )
        # Reverse so oldest-first (chronological) for the LLM context window
        rows = cursor.fetchall()
        return [{"role": r, "content": c} for r, c in reversed(rows)]


def clear_session(session_id: str):
    """Wipe conversation history for a session (the 'New Chat' action)."""
    with _get_connection() as conn:
        conn.execute("DELETE FROM chat_history WHERE session_id = ?", (session_id,))


# ==========================================================================
# Section 5: Agent Event Log (feeds the Admin Panel)
# ==========================================================================

def log_agent_event(agent_name: str, event_type: str, content: str, context: dict = None):
    """
    Record an internal agent event. This is the persistent version of GLOBAL_LOG.
    The Admin Panel polls these for the 2.5D visualization.
    """
    ctx_json = json.dumps(context or {}, default=str)
    with _get_connection() as conn:
        conn.execute(
            "INSERT INTO agent_events (agent_name, event_type, content, context) VALUES (?, ?, ?, ?)",
            (agent_name, event_type, content, ctx_json)
        )


def get_agent_events(after_id: int = 0, limit: int = 50) -> List[Dict]:
    """Retrieve agent events after a given ID (for polling)."""
    with _get_connection() as conn:
        cursor = conn.execute(
            "SELECT id, agent_name, event_type, content, context, timestamp "
            "FROM agent_events WHERE id > ? ORDER BY id ASC LIMIT ?",
            (after_id, limit)
        )
        return [
            {
                "id": row[0], "agent": row[1], "type": row[2],
                "message": row[3], "context": json.loads(row[4] or "{}"),
                "timestamp": row[5]
            }
            for row in cursor.fetchall()
        ]


# ==========================================================================
# Section 6: Object Definitions (feeds the Librarian / Control Room)
# ==========================================================================

def define_object(name: str, description: str, tags: List[str], category: str = "object"):
    """Create or update a tagged definition."""
    tags_str = ",".join(tags)
    with _get_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO definitions (name, description, tags, category) VALUES (?, ?, ?, ?)",
            (name, description, tags_str, category)
        )


def search_definitions(query: str = "", category: str = "") -> List[Dict]:
    """Search definitions by name fragment or category."""
    with _get_connection() as conn:
        sql = "SELECT name, description, tags, category FROM definitions WHERE 1=1"
        params = []
        if query:
            sql += " AND (name LIKE ? OR tags LIKE ?)"
            params.extend([f"%{query}%", f"%{query}%"])
        if category:
            sql += " AND category = ?"
            params.append(category)
        sql += " ORDER BY name"

        cursor = conn.execute(sql, params)
        return [
            {"name": r[0], "description": r[1], "tags": r[2].split(","), "category": r[3]}
            for r in cursor.fetchall()
        ]
