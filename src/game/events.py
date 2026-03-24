from typing import Dict, Any, List, Callable
import time
import uuid

class GameEvent:
    """
    Represents a significant occurrence within the game sequence.
    Examples: EnemyKilled, ItemFound, PlayerDamaged
    """
    def __init__(self, event_type: str, data: Dict[str, Any], level: int = 1):
        self.id = str(uuid.uuid4())
        self.type = event_type
        self.data = data
        self.level = level
        self.timestamp = time.time()

class EventManager:
    """
    A simple publish-subscribe mediator for game events.
    """
    def __init__(self):
        self.subscribers: Dict[str, List[Callable]] = {}
        self.recent_events: List[GameEvent] = []
        
    def subscribe(self, event_type: str, callback: Callable):
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []
        self.subscribers[event_type].append(callback)
        
    def publish(self, event: GameEvent):
        # Keep recent events bounded to prevent memory leaks
        self.recent_events.append(event)
        if len(self.recent_events) > 50:
            self.recent_events.pop(0)
            
        if event.type in self.subscribers:
            for callback in self.subscribers[event.type]:
                try:
                    callback(event)
                except Exception as e:
                    print(f"Error in event handler for {event.type}: {e}")

# Global singleton event bus
GLOBAL_EVENT_BUS = EventManager()
