"""
Low-latency RAG (Chroma + Ollama) with fine-grained instrumentation.

This module is designed to be initialized once at startup and reused
for all requests.
"""

from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from typing import Dict, Iterable, List, Optional, Tuple

import chromadb
import requests

from backend.core.prompts import EDUQUILL_SYSTEM_PROMPT, build_rag_user_prompt
from backend.core.memory import get_history_messages

logger = logging.getLogger("rag_fast")

# -----------------------
# Config (env override)
# -----------------------
# Load .env early if python-dotenv is available.
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

OLLAMA_URL = os.getenv("OLLAMA_URL") or os.getenv("OLLAMA_BASE_URL") or "http://localhost:11434"
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
CHAT_MODEL = os.getenv("CHAT_MODEL", "mistral:7b-instruct-q4_K_M")

CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "data/chroma")
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "eduquill_knowledge_base")
RESET_ON_DIM_MISMATCH = os.getenv("RAG_RESET_COLLECTION_ON_DIM_MISMATCH", "false").lower() == "true"

TOP_K_DEFAULT = int(os.getenv("RAG_TOP_K", "6"))
MAX_CONTEXT_CHARS = int(os.getenv("RAG_MAX_CONTEXT_CHARS", "12000"))

CHUNK_SIZE = int(os.getenv("RAG_CHUNK_SIZE", "900"))
CHUNK_OVERLAP = int(os.getenv("RAG_CHUNK_OVERLAP", "120"))

EMBED_BATCH_SIZE = int(os.getenv("EMBED_BATCH_SIZE", "32"))

# Embedding provider: "ollama" (requires running Ollama) or "huggingface" (local CPU, no server needed)
EMBED_PROVIDER = os.getenv("EMBED_PROVIDER", "huggingface").lower()
HF_EMBED_MODEL = os.getenv("HF_EMBED_MODEL", "all-MiniLM-L6-v2")

ENABLE_RERANK = os.getenv("RAG_ENABLE_RERANK", "false").lower() == "true"
RERANK_TOP_N = int(os.getenv("RAG_RERANK_TOP_N", "6"))
RERANK_KEEP = int(os.getenv("RAG_RERANK_KEEP", "3"))

# -----------------------
# Singleton Chroma
# -----------------------
_client: Optional[chromadb.PersistentClient] = None
_collection = None
_lock = threading.Lock()
_embed_dim_cache: Optional[int] = None
_hf_embedding_model = None
_hf_lock = threading.Lock()


def _get_hf_embedder():
    """Lazy-load HuggingFace sentence-transformers embedder (runs on CPU)."""
    global _hf_embedding_model
    if _hf_embedding_model is None:
        with _hf_lock:
            if _hf_embedding_model is None:
                from backend.services.embeddings import EmbeddingService
                _hf_embedding_model = EmbeddingService(model_name=HF_EMBED_MODEL)
                logger.info("HuggingFace embedding model loaded: %s", HF_EMBED_MODEL)
    return _hf_embedding_model


def init_rag() -> None:
    """Initialize Chroma client + collection once."""
    global _client, _collection
    if _collection is not None:
        return
    with _lock:
        if _collection is not None:
            return
        _client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        _collection = _client.get_or_create_collection(
            name=CHROMA_COLLECTION,
            metadata={"hnsw:space": "cosine"},
        )
        _ensure_collection_embedding_dim(_collection)
        logger.info(
            "RAG initialized: collection=%s persist_dir=%s",
            CHROMA_COLLECTION,
            CHROMA_PERSIST_DIR,
        )


def _get_collection():
    if _collection is None:
        init_rag()
    return _collection


def _get_embed_dim() -> int:
    global _embed_dim_cache
    if _embed_dim_cache is None:
        probe = embed_texts(["embedding-dimension-probe"])
        _embed_dim_cache = len(probe[0]) if probe and probe[0] else 0
    return _embed_dim_cache


def _ensure_collection_embedding_dim(collection) -> None:
    """Validate collection embedding dimension and optionally reset."""
    try:
        expected_dim = _get_embed_dim()
    except Exception as e:
        logger.warning("Could not compute embedding dimension: %s", e)
        return

    meta = getattr(collection, "metadata", None) or {}
    stored_dim = meta.get("embedding_dim")

    if stored_dim is not None and stored_dim != expected_dim:
        message = (
            f"Chroma collection '{CHROMA_COLLECTION}' expects embedding_dim={stored_dim} "
            f"but current embed model returns {expected_dim}. "
            "You must reindex: delete the collection or use a new CHROMA_COLLECTION."
        )
        if RESET_ON_DIM_MISMATCH:
            logger.warning("%s Resetting collection (RAG_RESET_COLLECTION_ON_DIM_MISMATCH=true).", message)
            try:
                _client.delete_collection(name=CHROMA_COLLECTION)
            except Exception as e:
                raise RuntimeError(f"{message} Reset failed: {e}")
            # Recreate with correct metadata.
            new_meta = {"hnsw:space": "cosine", "embedding_dim": expected_dim}
            new_collection = _client.get_or_create_collection(
                name=CHROMA_COLLECTION,
                metadata=new_meta,
            )
            globals()["_collection"] = new_collection
            return
        raise RuntimeError(message)

    if stored_dim is None:
        try:
            collection.modify(metadata={**meta, "embedding_dim": expected_dim})
        except Exception:
            # Not critical; continue without metadata.
            pass


# -----------------------
# Embeddings (Ollama / HuggingFace)
# -----------------------
def embed_texts(texts: List[str]) -> List[List[float]]:
    """
    Embed a batch of texts.

    Uses EMBED_PROVIDER setting:
      - "huggingface" (default): local sentence-transformers on CPU (no server needed)
      - "ollama": Ollama embedding API (requires running Ollama server)

    If Ollama is selected but unreachable, automatically falls back to HuggingFace.
    """
    if not texts:
        return []

    if EMBED_PROVIDER == "huggingface":
        return _embed_texts_hf(texts)

    # Ollama provider with automatic fallback to HuggingFace
    try:
        return _embed_texts_ollama(texts)
    except Exception as e:
        logger.warning(
            "Ollama embedding failed (%s), falling back to HuggingFace.", e
        )
        return _embed_texts_hf(texts)


def _embed_texts_hf(texts: List[str]) -> List[List[float]]:
    """Embed using local HuggingFace sentence-transformers (no server needed)."""
    embedder = _get_hf_embedder()
    return embedder.embed_batch(texts)


def _embed_texts_ollama(texts: List[str]) -> List[List[float]]:
    """Embed using Ollama embedding API."""
    session = requests.Session()
    def _parse_embedding_response(data: Dict) -> Optional[List[List[float]]]:
        if isinstance(data, dict) and "embeddings" in data:
            return data["embeddings"]
        if isinstance(data, dict) and "embedding" in data:
            return [data["embedding"]]
        return None

    def _embed_single_via_embed_endpoint(text: str) -> List[float]:
        resp = session.post(
            f"{OLLAMA_URL}/api/embed",
            json={"model": EMBED_MODEL, "input": text},
            timeout=120,
        )
        if resp.status_code == 404:
            raise RuntimeError("Ollama /api/embed endpoint not available.")
        resp.raise_for_status()
        data = resp.json()
        parsed = _parse_embedding_response(data)
        if not parsed:
            raise RuntimeError(f"Unexpected /api/embed response: {data}")
        return parsed[0]

    # Try batch endpoint first.
    resp = session.post(
        f"{OLLAMA_URL}/api/embed",
        json={"model": EMBED_MODEL, "input": texts},
        timeout=120,
    )
    if resp.status_code != 404:
        if resp.ok:
            data = resp.json()
            parsed = _parse_embedding_response(data)
            if parsed:
                return parsed
        # If batch failed and we have multiple texts, try per-text on /api/embed
        if resp.status_code == 400 and len(texts) > 1:
            return [_embed_single_via_embed_endpoint(t) for t in texts]
        resp.raise_for_status()

    def _embed_via_openai_endpoint(batch: List[str]) -> List[List[float]]:
        resp = session.post(
            f"{OLLAMA_URL}/v1/embeddings",
            json={"model": EMBED_MODEL, "input": batch},
            timeout=120,
        )
        if resp.status_code == 404:
            raise RuntimeError("Ollama /v1/embeddings endpoint not available.")
        resp.raise_for_status()
        data = resp.json()
        items = data.get("data", [])
        if not items:
            raise RuntimeError(f"Unexpected /v1/embeddings response: {data}")
        items = sorted(items, key=lambda x: x.get("index", 0))
        return [item.get("embedding") for item in items]

    # Fallback: per-text embeddings endpoint (older Ollama).
    embeddings: List[List[float]] = []
    resp = session.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": EMBED_MODEL, "prompt": texts[0]},
        timeout=120,
    )
    if resp.status_code != 404:
        resp.raise_for_status()
        data = resp.json()
        embedding = data.get("embedding")
        if embedding is None:
            raise RuntimeError(f"Unexpected /api/embeddings response: {data}")
        embeddings.append(embedding)
        for text in texts[1:]:
            resp = session.post(
                f"{OLLAMA_URL}/api/embeddings",
                json={"model": EMBED_MODEL, "prompt": text},
                timeout=120,
            )
            resp.raise_for_status()
            data = resp.json()
            embedding = data.get("embedding")
            if embedding is None:
                raise RuntimeError(f"Unexpected /api/embeddings response: {data}")
            embeddings.append(embedding)
        return embeddings

    # Final fallback: OpenAI-compatible embeddings endpoint.
    return _embed_via_openai_endpoint(texts)


# -----------------------
# Chunking / Ingest
# -----------------------
def _chunk_text(text: str, chunk_size: int, overlap: int) -> List[str]:
    if not text:
        return []
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= chunk_size:
        return [text]
    chunks = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunk = text[start:end]
        chunks.append(chunk)
        if end >= len(text):
            break
        start = max(0, end - overlap)
    return chunks


def ingest_docs(docs: List[Dict]) -> Dict[str, int]:
    """
    Ingest docs into Chroma.
    Each doc should include: {id, text, metadata}.
    """
    collection = _get_collection()

    total_chunks = 0
    ids: List[str] = []
    metadatas: List[Dict] = []
    documents: List[str] = []

    for doc in docs:
        doc_id = doc["id"]
        text = doc.get("text", "")
        meta = doc.get("metadata", {})
        chunks = _chunk_text(text, CHUNK_SIZE, CHUNK_OVERLAP)
        for i, chunk in enumerate(chunks):
            ids.append(f"{doc_id}_{i}")
            metadatas.append({**meta, "doc_id": doc_id, "chunk_index": i})
            documents.append(chunk)
        total_chunks += len(chunks)

    # Embed in batches
    embeddings: List[List[float]] = []
    for i in range(0, len(documents), EMBED_BATCH_SIZE):
        batch = documents[i : i + EMBED_BATCH_SIZE]
        embeddings.extend(embed_texts(batch))

    # Upsert
    if ids:
        collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=embeddings,
        )

    return {"docs": len(docs), "chunks": total_chunks}


# -----------------------
# Query / Context
# -----------------------
def query_rag(
    question: str,
    top_k: int = TOP_K_DEFAULT,
    max_context_chars: int = MAX_CONTEXT_CHARS,
) -> Tuple[str, List[Dict], Dict[str, float]]:
    """
    Retrieve context for a question (no LLM generation).
    Returns (context_text, sources, timings).
    """
    timings: Dict[str, float] = {}
    total_start = time.perf_counter()

    # Query embedding
    t0 = time.perf_counter()
    query_emb = embed_texts([question])[0]
    timings["query_embedding_ms"] = (time.perf_counter() - t0) * 1000

    # Chroma query
    t0 = time.perf_counter()
    collection = _get_collection()
    try:
        result = collection.query(
            query_embeddings=[query_emb],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as e:
        msg = str(e)
        if "dimension" in msg.lower():
            if RESET_ON_DIM_MISMATCH:
                logger.warning(
                    "Embedding dimension mismatch. Resetting collection '%s' and returning empty context.",
                    CHROMA_COLLECTION,
                )
                try:
                    _client.delete_collection(name=CHROMA_COLLECTION)
                    new_collection = _client.get_or_create_collection(
                        name=CHROMA_COLLECTION,
                        metadata={"hnsw:space": "cosine", "embedding_dim": _get_embed_dim()},
                    )
                    globals()["_collection"] = new_collection
                except Exception as reset_err:
                    raise RuntimeError(
                        "Collection embedding dimension mismatch and auto-reset failed. "
                        "Delete the existing Chroma collection or set a new CHROMA_COLLECTION, "
                        "then re-ingest documents."
                    ) from reset_err
                # Return empty context so the request can proceed.
                timings["chroma_query_ms"] = (time.perf_counter() - t0) * 1000
                timings["context_build_ms"] = 0.0
                timings["total_ms"] = (time.perf_counter() - total_start) * 1000
                return "", [], timings
            raise RuntimeError(
                "Collection embedding dimension mismatch. "
                "Delete the existing Chroma collection or set a new CHROMA_COLLECTION, "
                "then re-ingest documents."
            ) from e
        raise
    timings["chroma_query_ms"] = (time.perf_counter() - t0) * 1000

    docs = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]

    # Optional reranker (disabled by default)
    if ENABLE_RERANK and len(docs) > 1:
        docs = docs[:RERANK_TOP_N]
        metadatas = metadatas[:RERANK_TOP_N]
        distances = distances[:RERANK_TOP_N]
        # Placeholder for reranker logic.
        docs = docs[:RERANK_KEEP]
        metadatas = metadatas[:RERANK_KEEP]
        distances = distances[:RERANK_KEEP]

    # Build compact context
    t0 = time.perf_counter()
    sources: List[Dict] = []
    context_chunks: List[str] = []
    current_len = 0
    for i, (doc, meta, score) in enumerate(zip(docs, metadatas, distances), start=1):
        if not doc:
            continue
        chunk = f"[Source {i}]\n{doc.strip()}"
        if current_len + len(chunk) > max_context_chars:
            break
        context_chunks.append(chunk)
        current_len += len(chunk)
        sources.append(
            {
                "doc_id": meta.get("doc_id", ""),
                "title": meta.get("title", ""),
                "chunk_index": meta.get("chunk_index", -1),
                "text": doc,
                "score": float(score) if score is not None else 0.0,
            }
        )
    context_text = "\n\n".join(context_chunks)
    timings["context_build_ms"] = (time.perf_counter() - t0) * 1000

    timings["total_ms"] = (time.perf_counter() - total_start) * 1000
    return context_text, sources, timings


# -----------------------
# Streaming LLM (Ollama / Groq)
# -----------------------
def stream_chat_ollama(messages: List[Dict], model: Optional[str] = None) -> Tuple[Iterable[str], Dict[str, float]]:
    """
    Stream tokens from Ollama chat API.
    Returns (token_iter, timings) where timings are filled as streaming progresses.
    """
    timings: Dict[str, float] = {"llm_time_to_first_token_ms": 0.0, "llm_total_ms": 0.0}
    start = time.perf_counter()
    first_token_at: Optional[float] = None

    def _iter():
        nonlocal first_token_at
        resp = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={"model": model or CHAT_MODEL, "messages": messages, "stream": True},
            stream=True,
            timeout=120,
        )
        resp.raise_for_status()
        for line in resp.iter_lines():
            if not line:
                continue
            data = json.loads(line.decode("utf-8"))
            token = data.get("message", {}).get("content", "")
            if token:
                if first_token_at is None:
                    first_token_at = time.perf_counter()
                    timings["llm_time_to_first_token_ms"] = (first_token_at - start) * 1000
                yield token
            if data.get("done"):
                break
        timings["llm_total_ms"] = (time.perf_counter() - start) * 1000

    return _iter(), timings


def generate_groq(
    messages: List[Dict],
    model: str,
    api_key: Optional[str] = None,
) -> Tuple[str, Dict[str, float]]:
    """
    Generate answer using Groq cloud API via LLM manager.
    Returns (answer, timings).
    """
    from backend.core.llm_manager import get_llm
    from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

    timings: Dict[str, float] = {"llm_time_to_first_token_ms": 0.0, "llm_total_ms": 0.0}
    start = time.perf_counter()

    llm = get_llm(model=model, provider_type="groq", api_key=api_key)

    # Convert dict messages to LangChain message objects
    lc_messages = []
    for m in messages:
        role = m["role"]
        content = m["content"]
        if role == "system":
            lc_messages.append(SystemMessage(content=content))
        elif role == "assistant":
            lc_messages.append(AIMessage(content=content))
        else:
            lc_messages.append(HumanMessage(content=content))

    response = llm.invoke(lc_messages)
    answer = response.content if hasattr(response, "content") else str(response)

    timings["llm_total_ms"] = (time.perf_counter() - start) * 1000
    timings["llm_time_to_first_token_ms"] = timings["llm_total_ms"]  # non-streaming
    return answer, timings


def stream_answer(
    question: str,
    context: str,
    session_id: Optional[str] = None,
    model: Optional[str] = None,
    provider_type: str = "ollama",
    api_key: Optional[str] = None,
) -> Tuple[str, Dict[str, float]]:
    """
    Generate an answer using the selected LLM provider.
    Supports both Ollama (local) and Groq (cloud).
    Returns (answer, timings).
    """
    timings: Dict[str, float] = {}
    t0 = time.perf_counter()

    # Build messages (system + history + current)
    messages: List[Dict] = [{"role": "system", "content": EDUQUILL_SYSTEM_PROMPT}]
    if session_id:
        history = get_history_messages(session_id, limit=6)
        for msg in history:
            role = "assistant" if msg.type == "ai" else "user"
            messages.append({"role": role, "content": msg.content})

    user_prompt = build_rag_user_prompt(question, context)
    messages.append({"role": "user", "content": user_prompt})
    timings["prompt_build_ms"] = (time.perf_counter() - t0) * 1000

    use_model = model or CHAT_MODEL

    if provider_type == "groq":
        answer, llm_timings = generate_groq(
            messages, model=use_model, api_key=api_key
        )
        timings.update(llm_timings)
        return answer, timings

    # Default: Ollama streaming
    token_iter, stream_timings = stream_chat_ollama(messages, model=use_model)

    answer_parts: List[str] = []
    for token in token_iter:
        answer_parts.append(token)

    timings.update(stream_timings)
    return "".join(answer_parts), timings


# -----------------------
# Optional: sentence buffer for early TTS
# -----------------------
def iter_sentence_chunks(token_iter: Iterable[str]) -> Iterable[str]:
    """
    Buffer tokens and yield when a sentence-ending punctuation is seen.
    This can be used to start TTS early.
    """
    buffer = ""
    for token in token_iter:
        buffer += token
        if re.search(r"[.!?]\\s*$", buffer):
            yield buffer
            buffer = ""
    if buffer:
        yield buffer
