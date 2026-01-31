"""
RAG Agent.

This module implements the main RAG (Retrieval-Augmented Generation) agent
for the conversational chatbot functionality.
"""

from typing import Dict, List, Optional, Tuple
import asyncio

from backend.agents.base_agent import BaseAgent
from backend.services.retrieval import RetrievalService, rag_answer
from backend.services.vector_store import VectorStore
from backend.core.memory import ConversationMemory, add_message, get_history_messages
from backend.core.llm_manager import LLMManager, get_llm
from backend.core.prompts import EDUQUILL_SYSTEM_PROMPT, build_rag_user_prompt, format_context


class RAGAgent(BaseAgent):
    """Agent for RAG-based conversational responses."""
    
    def __init__(
        self, 
        llm_manager: Optional[LLMManager] = None, 
        retrieval_service: Optional[RetrievalService] = None
    ):
        """
        Initialize RAG agent.
        
        Args:
            llm_manager: LLM manager instance
            retrieval_service: Document retrieval service
        """
        super().__init__(name="RAG Agent", description="RAG-based Q&A agent")
        
        self.llm_manager = llm_manager or LLMManager()
        self.retrieval_service = retrieval_service or RetrievalService()
        self._memories: Dict[str, ConversationMemory] = {}
    
    def _get_or_create_memory(self, session_id: str) -> ConversationMemory:
        """Get or create memory for a session."""
        if session_id not in self._memories:
            self._memories[session_id] = ConversationMemory(session_id)
        return self._memories[session_id]
    
    async def run(self, input_data: Dict) -> Dict:
        """
        Process query with RAG.
        
        Args:
            input_data: Dictionary containing:
                - query: User's question
                - session_id: Session identifier
                - k: Number of documents to retrieve (default 5)
                - include_sources: Whether to include sources (default True)
                - model: LLM model name (optional)
                - provider_type: LLM provider (optional)
                - api_key: API key for cloud providers (optional)
        
        Returns:
            Dictionary containing:
                - response: Generated answer
                - sources: List of source documents
                - session_id: Session identifier
        """
        query = input_data.get("query", "")
        session_id = input_data.get("session_id", "default")
        k = input_data.get("k", 5)
        include_sources = input_data.get("include_sources", True)
        model = input_data.get("model", "llama3")
        provider_type = input_data.get("provider_type", "ollama")
        api_key = input_data.get("api_key")
        
        # Retrieve relevant documents
        result = self.retrieval_service.retrieve(query, k=k)
        context, sources = self.retrieval_service.format_retrieved_context(result)
        
        # Get conversation history
        # Get conversation history (last 3 turns = 6 messages)
        history = get_history_messages(session_id, limit=6)
        
        # Build prompt
        user_prompt = build_rag_user_prompt(query, context)
        
        # Generate response
        from langchain_core.messages import HumanMessage, SystemMessage
        
        messages = [SystemMessage(content=EDUQUILL_SYSTEM_PROMPT)]
        messages.extend(history)
        messages.append(HumanMessage(content=user_prompt))
        
        llm = get_llm(model=model, provider_type=provider_type, api_key=api_key)
        
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, lambda: llm.invoke(messages))
        answer = response.content if hasattr(response, 'content') else str(response)
        
        # Update memory
        add_message(session_id, query, answer)
        
        return {
            "response": answer,
            "sources": sources if include_sources else [],
            "session_id": session_id
        }
    
    async def query(
        self,
        query: str,
        session_id: str = "default",
        k: int = 5,
        model: str = "llama3",
        provider_type: str = "ollama",
        api_key: Optional[str] = None
    ) -> Tuple[str, List[Dict]]:
        """
        Convenience method to query the RAG agent.
        
        Args:
            query: User's question
            session_id: Session identifier
            k: Number of documents to retrieve
            model: LLM model name
            provider_type: LLM provider
            api_key: Optional API key
            
        Returns:
            Tuple of (answer string, list of sources)
        """
        result = await self.run({
            "query": query,
            "session_id": session_id,
            "k": k,
            "model": model,
            "provider_type": provider_type,
            "api_key": api_key
        })
        
        return result["response"], result["sources"]


# Convenience function for direct use
async def ask_eduquill(
    query: str,
    session_id: str = "default",
    k: int = 5,
    model: str = "llama3",
    provider_type: str = "ollama",
    api_key: Optional[str] = None
) -> Tuple[str, Dict]:
    """
    Ask EduQuill a question using the RAG pipeline.
    
    This is a convenience function that creates a RAG agent and processes the query.
    
    Args:
        query: User's question
        session_id: Session identifier for conversation memory
        k: Number of documents to retrieve
        model: LLM model name
        provider_type: LLM provider (ollama or groq)
        api_key: Optional API key for cloud providers
        
    Returns:
        Tuple of (answer string, metadata dict with sources)
    """
    return await rag_answer(
        query=query,
        k=k,
        session_id=session_id,
        model=model,
        provider_type=provider_type,
        api_key=api_key
    )
