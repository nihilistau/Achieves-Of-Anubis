"""
Async Task Queue (Ticket Bidding System)
=========================================
Implements the concurrent narrative task queue described in
`docs/AGENTSCOPE_FUNDAMENTALS.md` section 5.1.

Usage:
    from framework.task_queue import TASK_QUEUE, TaskTicket, TaskPriority

    ticket = TaskTicket(
        event_type="NARRATIVE_REQUEST",
        payload={"event": "move_north", "context": state_dict},
        priority=TaskPriority.HIGH,
    )
    await TASK_QUEUE.enqueue(ticket)
"""

import asyncio
import uuid
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, Callable, Coroutine, Dict, Optional
import time


class TaskPriority(IntEnum):
    """Higher number = processed first."""
    LOW = 1          # Background enrichment (pre-fetch RAG context for next turn)
    NORMAL = 5       # Standard narrative generation
    HIGH = 10        # Active combat / player action response
    CRITICAL = 20    # Game-critical (boss spawn, level transition)


@dataclass(order=True)
class TaskTicket:
    """A unit of work submitted to the task queue."""
    priority: int = field(default=int(TaskPriority.NORMAL), compare=True)
    created_at: float = field(default_factory=time.monotonic, compare=True)
    
    # Not compared — payload for the worker
    ticket_id: str = field(default_factory=lambda: str(uuid.uuid4()), compare=False)
    event_type: str = field(default="NARRATIVE_REQUEST", compare=False)
    payload: Dict[str, Any] = field(default_factory=dict, compare=False)
    callback: Optional[Callable[..., Coroutine]] = field(default=None, compare=False)

    def __init__(
        self,
        event_type: str,
        payload: Dict[str, Any],
        priority: TaskPriority = TaskPriority.NORMAL,
        callback: Optional[Callable] = None
    ):
        self.priority = -int(priority)  # Negate for min-heap (highest priority = first out)
        self.created_at = time.monotonic()
        self.ticket_id = str(uuid.uuid4())
        self.event_type = event_type
        self.payload = payload
        self.callback = callback


class NarrativeTaskQueue:
    """
    Priority-based async task queue for agent workloads.
    
    Prevents request pile-up during rapid player input (e.g. fast 
    movement) by debouncing NARRATIVE_REQUEST tickets.
    Multiple LORE_RETRIEVAL tickets can run concurrently.
    """

    def __init__(self, debounce_ms: int = 300, max_concurrent: int = 3):
        self._queue: asyncio.PriorityQueue = asyncio.PriorityQueue()
        self._workers: list = []
        self._running = False
        self._debounce_ms = debounce_ms
        self._max_concurrent = max_concurrent
        self._pending_narrative: Optional[str] = None  # Debounce tracking
        self._metrics = {
            "processed": 0,
            "debounced": 0,
            "errors": 0,
        }

    async def enqueue(self, ticket: TaskTicket) -> str:
        """Submit a ticket. Returns the ticket ID."""
        # Debounce NARRATIVE_REQUEST — discard older pending requests
        if ticket.event_type == "NARRATIVE_REQUEST":
            if self._pending_narrative:
                self._metrics["debounced"] += 1
            self._pending_narrative = ticket.ticket_id

        await self._queue.put(ticket)
        return ticket.ticket_id

    async def _worker(self):
        """Pull and execute tickets from the queue."""
        while self._running:
            try:
                ticket: TaskTicket = await asyncio.wait_for(
                    self._queue.get(), timeout=1.0
                )
                # Skip debounced narrative requests
                if (ticket.event_type == "NARRATIVE_REQUEST"
                        and self._pending_narrative != ticket.ticket_id):
                    self._queue.task_done()
                    continue

                if ticket.event_type == "NARRATIVE_REQUEST":
                    self._pending_narrative = None

                if ticket.callback:
                    try:
                        await ticket.callback(ticket.payload)
                        self._metrics["processed"] += 1
                    except Exception as e:
                        self._metrics["errors"] += 1
                        print(f"[TaskQueue] Error processing {ticket.ticket_id}: {e}")

                self._queue.task_done()

            except asyncio.TimeoutError:
                continue

    async def start(self):
        """Start the queue workers."""
        self._running = True
        self._workers = [
            asyncio.create_task(self._worker())
            for _ in range(self._max_concurrent)
        ]

    async def stop(self):
        """Gracefully stop the queue."""
        self._running = False
        for w in self._workers:
            w.cancel()

    def get_metrics(self) -> Dict[str, Any]:
        return {**self._metrics, "queue_depth": self._queue.qsize()}


# Singleton queue — used across the app
TASK_QUEUE = NarrativeTaskQueue(debounce_ms=300, max_concurrent=3)
