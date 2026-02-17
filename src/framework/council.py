"""
Narrative Council (Framework Component)
=======================================

The abstract orchestrator that coordinates the "Soft Engine" (Agents).
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List

class NarrativeCouncil(ABC):
    """
    A template for creating game-specific Narrative Councils.
    Subclass this for 'Scarab Council', 'Space Council', etc.
    """
    
    @abstractmethod
    def deliberate(self, event_type: str, context: Dict[str, Any]) -> str:
        """
        Orchestrate the conversation between agents (Proposer, Critic, Judge).
        """
        pass
