"""
Agent Logger — Dual-Write Logging
==================================

Fast in-memory deque for Admin Panel polling + SQLite persistence via SessionStore.
The deque gives sub-millisecond reads for the frontend; SQLite survives restarts.
"""

import time
from collections import deque


class AgentLogger:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AgentLogger, cls).__new__(cls)
            cls._instance.logs = deque(maxlen=100)
            cls._instance.counter = 0
        return cls._instance

    def _sanitize_paths(self, text: str) -> str:
        """Removes absolute file paths from text to comply with Security Gate 2."""
        import re
        # Windows paths (e.g., C:\Users\...)
        text = re.sub(r'[a-zA-Z]:\\[\\\w\s\.\-]+', '[REDACTED_PATH]', text)
        # Linux paths (e.g., /home/user/...)
        text = re.sub(r'/(?:home|usr|var|etc|bin|lib|opt|root|tmp)/[\w\s\.\-/]+', '[REDACTED_PATH]', text)
        return text

    def log(self, agent_name: str, message: str, context: dict = None):
        # Security: Sanitize absolute paths before logging
        message = self._sanitize_paths(message)
        if context:
            context = {k: (self._sanitize_paths(v) if isinstance(v, str) else v) for k, v in context.items()}

        entry = {
            "id": self.counter,
            "timestamp": time.time(),
            "agent": agent_name,
            "message": message,
            "context": context or {}
        }
        self.logs.append(entry)
        self.counter += 1

        # Dual-write: persist to SQLite (fail-safe, never block the caller)
        try:
            from framework.session_store import log_agent_event
            log_agent_event(agent_name, "log", message, context)
        except Exception:
            pass  # SQLite write failure must never break agent flow

    def get_logs(self, after_id: int = -1):
        return [log for log in self.logs if log["id"] > after_id]


# Global Instance
GLOBAL_LOG = AgentLogger()
