"""
LLM Manager.

This module manages LLM initialization, configuration, and interaction
supporting multiple providers (Ollama, Groq).
"""

from typing import List, Literal, Optional
import asyncio
import os

# Default settings
DEFAULT_MODEL = "llama-3.1-8b-instant"
DEFAULT_PROVIDER = "groq"
DEFAULT_GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")


def get_groq_api_key() -> str:
    """Get the Groq API key from environment or default."""
    return os.getenv("GROQ_API_KEY", DEFAULT_GROQ_API_KEY)

try:
    from langchain_ollama import ChatOllama
except ImportError:
    from langchain_community.chat_models import ChatOllama

try:
    from langchain_groq import ChatGroq
except ImportError:
    ChatGroq = None

from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.language_models.chat_models import BaseChatModel


def get_llm(
    model: str = "llama3", 
    provider_type: Literal["ollama", "groq"] = "ollama",
    api_key: Optional[str] = None,
    temperature: float = 0.7
) -> BaseChatModel:
    """
    Get LangChain LLM instance based on provider type.
    
    Args:
        model: Model name (e.g., "llama3", "mistral", "llama-3.1-8b-instant")
        provider_type: Either "ollama" for local or "groq" for API
        api_key: Optional API key for Groq
        temperature: Temperature for generation
    
    Returns:
        BaseChatModel instance (ChatOllama or ChatGroq)
    """
    if provider_type == "groq":
        if ChatGroq is None:
            raise ImportError(
                "langchain-groq is not installed. Install it with: pip install langchain-groq"
            )
        # Use provided API key or fallback to environment variable
        groq_api_key = api_key or os.getenv("GROQ_API_KEY")
        if not groq_api_key:
            raise ValueError(
                "Groq API key is required. Please provide it in the request or set GROQ_API_KEY environment variable."
            )
        return ChatGroq(
            model=model,
            groq_api_key=groq_api_key,
            temperature=temperature,
        )
    else:  # ollama
        return ChatOllama(
            model=model,
            base_url="http://localhost:11434",
            temperature=temperature,
        )


class LLMManager:
    """Manager for LLM operations with support for multiple providers."""
    
    def __init__(
        self,
        provider: Literal["ollama", "groq"] = "ollama",
        model_name: str = "llama3",
        temperature: float = 0.7,
        api_key: Optional[str] = None
    ):
        """
        Initialize LLM manager.
        
        Args:
            provider: LLM provider (ollama, groq)
            model_name: Name of the model to use
            temperature: Temperature for generation
            api_key: Optional API key for cloud providers
        """
        self.provider = provider
        self.model_name = model_name
        self.temperature = temperature
        self.api_key = api_key
        
        # Initialize LLM
        self.llm = get_llm(
            model=model_name,
            provider_type=provider,
            api_key=api_key,
            temperature=temperature
        )
    
    async def generate(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        history: Optional[List] = None
    ) -> str:
        """
        Generate completion for a prompt.
        
        Args:
            prompt: User prompt
            system_message: Optional system message
            history: Optional conversation history
            
        Returns:
            Generated text
        """
        messages = []
        
        # Add system message
        if system_message:
            messages.append(SystemMessage(content=system_message))
        
        # Add conversation history
        if history:
            messages.extend(history)
        
        # Add user prompt
        messages.append(HumanMessage(content=prompt))
        
        # Run in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None, 
            lambda: self.llm.invoke(messages)
        )
        
        return response.content if hasattr(response, 'content') else str(response)
    
    def generate_sync(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        history: Optional[List] = None
    ) -> str:
        """
        Synchronous version of generate.
        
        Args:
            prompt: User prompt
            system_message: Optional system message
            history: Optional conversation history
            
        Returns:
            Generated text
        """
        messages = []
        
        if system_message:
            messages.append(SystemMessage(content=system_message))
        
        if history:
            messages.extend(history)
        
        messages.append(HumanMessage(content=prompt))
        
        response = self.llm.invoke(messages)
        return response.content if hasattr(response, 'content') else str(response)
    
    def switch_model(
        self, 
        model_name: str, 
        provider: Optional[str] = None,
        api_key: Optional[str] = None
    ):
        """
        Switch to a different model.
        
        Args:
            model_name: Name of the new model
            provider: Optional new provider
            api_key: Optional new API key
        """
        if provider:
            self.provider = provider
        if api_key:
            self.api_key = api_key
        
        self.model_name = model_name
        self.llm = get_llm(
            model=model_name,
            provider_type=self.provider,
            api_key=self.api_key,
            temperature=self.temperature
        )
