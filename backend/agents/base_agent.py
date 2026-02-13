"""
Base Agent Class.

This module provides the base class for all AI agents in the system.
All specialized agents should inherit from this class.
"""

from abc import ABC, abstractmethod


class BaseAgent(ABC):
    """Base class for all AI agents."""
    
    def __init__(self):
        """Initialize the base agent."""
        pass
    
    @abstractmethod
    async def process(self, input_data: dict) -> dict:
        """
        Process input and return response.
        
        Args:
            input_data: Input data for the agent
            
        Returns:
            Agent output as dictionary
        """
        pass
