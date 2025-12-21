"""
Retrieval Service.

This module implements the retrieval component of the RAG pipeline,
combining vector search and context formatting.
"""

from typing import List, Dict, Optional, Tuple
import asyncio

from backend.services.vector_store import VectorStore
from backend.core.llm_manager import get_llm
from backend.core.prompts import EDUQUILL_SYSTEM_PROMPT, build_rag_user_prompt, format_context
from backend.core.memory import get_memory, add_message, get_history_messages


class RetrievalService:
    """Service for retrieving relevant documents and generating answers."""
    
    def __init__(self, vector_store: Optional[VectorStore] = None):
        """
        Initialize retrieval service.
        
        Args:
            vector_store: Vector database service (creates new one if not provided)
        """
        self.vector_store = vector_store or VectorStore()
    
    def retrieve(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict] = None
    ) -> Dict:
        """
        Retrieve relevant documents for a query.
        
        Args:
            query: User query
            k: Number of documents to retrieve
            filter: Optional metadata filter
            
        Returns:
            Dictionary with documents, metadatas, and scores
        """
        return self.vector_store.similarity_search(query, k=k, filter=filter)
    
    def format_retrieved_context(self, result: Dict) -> Tuple[str, List[Dict]]:
        """
        Format retrieved documents as context string.
        
        Args:
            result: Result from vector store query
            
        Returns:
            Tuple of (formatted context string, list of source info)
        """
        docs = result["documents"][0] if result["documents"] else []
        metadatas = result["metadatas"][0] if result["metadatas"] else []
        distances = result["distances"][0] if result["distances"] else []
        
        # Format context
        context = format_context(docs)
        
        # Build source info
        sources = []
        for text, meta, score in zip(docs, metadatas, distances):
            sources.append({
                "doc_id": meta.get("doc_id", ""),
                "title": meta.get("title", ""),
                "chunk_index": meta.get("chunk_index", -1),
                "text": text,
                "score": float(score)
            })
        
        return context, sources


async def rag_answer(
    query: str, 
    k: int = 5, 
    session_id: Optional[str] = None,
    model: str = "llama3",
    provider_type: str = "ollama",
    api_key: Optional[str] = None,
    emotion: Optional[str] = None
) -> Tuple[str, Dict]:
    """
    Perform RAG query - retrieve documents and generate answer.
    
    Args:
        query: User's question
        k: Number of documents to retrieve
        session_id: Optional session ID for conversation memory
        model: LLM model name
        provider_type: LLM provider (ollama or groq)
        api_key: Optional API key for cloud providers
        emotion: Detected user emotion string
    
    Returns:
        Tuple of (answer string, metadata dict with sources)
    """
    # Initialize services
    store = VectorStore()
    
    # Retrieve relevant documents
    result = store.query(query, top_k=k)
    
    docs: List[str] = result["documents"][0] if result["documents"] else []
    metadatas = result["metadatas"][0] if result["metadatas"] else []
    distances = result["distances"][0] if result["distances"] else []
    
    # Generate answer
    answer = await generate_answer(
        query, 
        docs, 
        session_id=session_id,
        model=model,
        provider_type=provider_type,
        api_key=api_key,
        emotion=emotion
    )
    
    return answer, {
        "docs": docs,
        "metadatas": metadatas,
        "scores": distances,
    }


async def generate_answer(
    query: str,
    contexts: List[str],
    session_id: Optional[str] = None,
    model: str = "llama3",
    provider_type: str = "ollama",
    api_key: Optional[str] = None,
    emotion: Optional[str] = None
) -> str:
    """
    Generate answer using LLM with conversation memory.
    
    STRICT MODE: Only answers questions related to the provided context.
    Refuses to answer questions outside the application context.
    
    Args:
        query: User's question
        contexts: List of relevant context chunks
        session_id: Optional session ID for memory
        model: LLM model name
        provider_type: LLM provider type
        api_key: Optional API key
        emotion: Detected user emotion
        
    Returns:
        Generated answer string
    """
    from langchain_core.messages import HumanMessage, SystemMessage
    
    # Format context
    context_text = format_context(contexts)
    
    # Build messages list
    system_prompt_text = EDUQUILL_SYSTEM_PROMPT
    
    # ACCOMMODATE EMOTION
    if emotion:
        system_prompt_text += f"\n\nCURRENT USER EMOTION: {emotion}\nYou are an empathetic assistant. Adapt your tone to match or soothe the user's emotion stated above."
        
    messages = [SystemMessage(content=system_prompt_text)]
    
    # Add conversation history if session exists
    if session_id:
        history_messages = get_history_messages(session_id)
        messages.extend(history_messages)
    
    # Add current query with context
    user_prompt = build_rag_user_prompt(query, context_text)
    messages.append(HumanMessage(content=user_prompt))
    
    # Get LLM
    llm = get_llm(model=model, provider_type=provider_type, api_key=api_key)
    
    # Run in thread pool to avoid blocking
    loop = asyncio.get_event_loop()
    response = await loop.run_in_executor(None, lambda: llm.invoke(messages))
    
    return response.content if hasattr(response, 'content') else str(response)
