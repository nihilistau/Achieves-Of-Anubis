"""
Abstract Base Classes for the AgentScope Game Framework.
This module defines the contract between any Game Engine and the Narrative Council.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any

class StateInterface(ABC):
    """
    Any game engine wishing to use the Narrative Council MUST implement this interface.
    This ensures the 'Hard' engine exposes its internal state in a standard way.
    """
    
    @abstractmethod
    def get_context(self) -> Dict[str, Any]:
        """
        Return the current context (Position, Biome, active actors).
        """
        pass

    @abstractmethod
    def validate_action(self, action: str) -> bool:
        """
        The 'Hard' engine must validate if an action is physically possible.
        """
        pass
