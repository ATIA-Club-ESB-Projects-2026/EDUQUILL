"""
RAG Agent.

This module implements the main RAG (Retrieval-Augmented Generation) agent
for the conversational chatbot functionality.
"""

from typing import Dict, List, Optional, Tuple

from backend.agents.base_agent import BaseAgent
from backend.services.retrieval import rag_answer
from backend.core.memory import add_message
from backend.services.rag_fast import query_rag, stream_answer


class RAGAgent(BaseAgent):
    """Agent for RAG-based conversational responses."""
    
    def __init__(self):
        """
        Initialize RAG agent.
        """
        super().__init__()
        self.name = "RAG Agent"
        self.description = "RAG-based Q&A agent"
    
    async def process(self, input_data: dict) -> dict:
        """Implement BaseAgent abstract method — delegates to run()."""
        return await self.run(input_data)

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
        max_context_chars = input_data.get("max_context_chars")
        max_chunk_chars = input_data.get("max_chunk_chars")
        max_chunk_sentences = input_data.get("max_chunk_sentences")
        extract_sentences = input_data.get("extract_sentences")
        strip_boilerplate = input_data.get("strip_boilerplate")
        history_limit = input_data.get("history_limit")
        extra_instruction = input_data.get("extra_instruction")
        doc_type = input_data.get("doc_type")
        
        # Low-latency retrieval (no LLM)
        query_kwargs = {"top_k": k}
        if max_context_chars is not None:
            query_kwargs["max_context_chars"] = max_context_chars
        if max_chunk_chars is not None:
            query_kwargs["max_chunk_chars"] = max_chunk_chars
        if max_chunk_sentences is not None:
            query_kwargs["max_chunk_sentences"] = max_chunk_sentences
        if extract_sentences is not None:
            query_kwargs["extract_sentences"] = extract_sentences
        if strip_boilerplate is not None:
            query_kwargs["strip_boilerplate"] = strip_boilerplate
        if doc_type is not None:
            query_kwargs["doc_type"] = doc_type
        context, sources, retrieval_timings = query_rag(query, **query_kwargs)

        # Generate LLM answer (Ollama or Groq)
        answer, llm_timings = stream_answer(
            question=query,
            context=context,
            session_id=session_id,
            model=model,
            extra_instruction=extra_instruction,
            history_limit=history_limit,
            provider_type=provider_type,
            api_key=api_key,
        )

        # Log timings (retrieval + LLM)
        total_ms = retrieval_timings.get("total_ms", 0.0) + llm_timings.get(
            "llm_total_ms", 0.0
        )
        print(
            "RAG timings ms: "
            f"query_embedding={retrieval_timings.get('query_embedding_ms', 0):.1f} "
            f"chroma_query={retrieval_timings.get('chroma_query_ms', 0):.1f} "
            f"context_build={retrieval_timings.get('context_build_ms', 0):.1f} "
            f"prompt_build={llm_timings.get('prompt_build_ms', 0):.1f} "
            f"ttft={llm_timings.get('llm_time_to_first_token_ms', 0):.1f} "
            f"llm_total={llm_timings.get('llm_total_ms', 0):.1f} "
            f"total={total_ms:.1f}"
        )
        
        # Update memory
        add_message(session_id, query, answer)
        
        timings = {**retrieval_timings, **llm_timings}
        timings["rag_total_ms"] = retrieval_timings.get("total_ms", 0.0) + llm_timings.get(
            "llm_total_ms", 0.0
        )

        return {
            "response": answer,
            "sources": sources if include_sources else [],
            "session_id": session_id,
            "timings": timings,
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
