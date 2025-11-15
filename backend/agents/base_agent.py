"""
Base Agent Class.

This module provides the base class for all AI agents in the system.
All specialized agents should inherit from this class.

TODO:
- Define base agent interface
- Implement common agent methods (initialize, run, cleanup)
- Add logging functionality
- Implement error handling
- Add agent state management
- Define agent communication protocol
"""

# from abc import ABC, abstractmethod
# from backend.core.llm_manager import LLMManager
# from backend.core.memory import ConversationMemory

# class BaseAgent(ABC):
#     """Base class for all AI agents."""
    
#     def __init__(self, name: str, llm_manager: LLMManager):
#         """
#         Initialize the base agent.
        
#         Args:
#             name: Name of the agent
#             llm_manager: LLM manager instance
#         """
#         pass
    
#     @abstractmethod
#     async def run(self, input_data: dict) -> dict:
#         """
#         Run the agent with given input.
        
#         Args:
#             input_data: Input data for the agent
            
#         Returns:
#             Agent output as dictionary
#         """
#         pass

# TODO: Implement base agent initialization
# TODO: Add common agent methods
# TODO: Implement agent lifecycle management
