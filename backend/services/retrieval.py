"""
Retrieval helpers (low-latency).

Thin wrappers around rag_fast for compatibility with existing routes.
"""

import os
from typing import Dict, Optional, Tuple

from backend.services.rag_fast import query_rag, stream_answer

_DEFAULT_PROVIDER = os.getenv("LLM_PROVIDER", "groq")
_DEFAULT_MODEL = os.getenv("CHAT_MODEL", "llama-3.1-8b-instant")
_DEFAULT_API_KEY = os.getenv("GROQ_API_KEY") or None


async def rag_answer(
    query: str,
    k: int = 6,
    session_id: Optional[str] = None,
    model: str = _DEFAULT_MODEL,
    provider_type: str = _DEFAULT_PROVIDER,
    api_key: Optional[str] = _DEFAULT_API_KEY,
    doc_type: Optional[str] = None,
) -> Tuple[str, Dict]:
    """
    Perform RAG query - retrieve documents and generate answer.
    Returns (answer, metadata dict with sources).

    Args:
        doc_type: If provided, only retrieve documents tagged with this type.
    """
    context, sources, retrieval_timings = query_rag(query, top_k=k, doc_type=doc_type)
    answer, llm_timings = stream_answer(
        question=query,
        context=context,
        session_id=session_id,
        model=model,
        provider_type=provider_type,
        api_key=api_key,
    )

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

    docs = [s.get("text", "") for s in sources]
    metadatas = [
        {
            "doc_id": s.get("doc_id", ""),
            "title": s.get("title", ""),
            "chunk_index": s.get("chunk_index", -1),
        }
        for s in sources
    ]
    scores = [s.get("score", 0.0) for s in sources]

    return answer, {"docs": docs, "metadatas": metadatas, "scores": scores}
