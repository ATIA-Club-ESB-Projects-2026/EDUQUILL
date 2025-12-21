"""
Chat Schemas.

Pydantic models for chat-related data validation.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from datetime import datetime


class ChatRequest(BaseModel):
    """Schema for chat request."""
    query: str = Field(..., description="User's question or message")
    session_id: Optional[str] = Field(None, description="Session ID for conversation memory")
    k: int = Field(default=5, description="Number of documents to retrieve")
    model: str = Field(default="llama3", description="LLM model name")
    provider_type: Literal["ollama", "groq"] = Field(default="ollama", description="LLM provider")
    api_key: Optional[str] = Field(None, description="API key for cloud providers")
    include_sources: bool = Field(default=True, description="Whether to include source citations")
    emotion: Optional[str] = Field(None, description="Detected user emotion (e.g. happy, sad)")


class ChatResponseSource(BaseModel):
    """Schema for source citation in chat response."""
    doc_id: str = Field(..., description="Document ID")
    title: str = Field(..., description="Document title")
    chunk_index: int = Field(..., description="Chunk index within document")
    text: str = Field(..., description="Text content of the chunk")
    score: float = Field(..., description="Relevance score")


class ChatResponse(BaseModel):
    """Schema for chat response."""
    answer: str = Field(..., description="Generated answer")
    sources: List[ChatResponseSource] = Field(default=[], description="Source citations")
    session_id: Optional[str] = Field(None, description="Session ID")


class Message(BaseModel):
    """Schema for a chat message."""
    role: Literal["user", "assistant", "system"] = Field(..., description="Message role")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Message timestamp")


class ChatHistory(BaseModel):
    """Schema for chat history."""
    session_id: str = Field(..., description="Session identifier")
    messages: List[Message] = Field(default=[], description="List of messages")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
