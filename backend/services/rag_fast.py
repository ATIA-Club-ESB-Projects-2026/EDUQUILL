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
from collections import OrderedDict
from typing import Dict, Iterable, List, Optional, Tuple

import chromadb
import requests
import numpy as np

from backend.core.prompts import EDUQUILL_SYSTEM_PROMPT, build_rag_user_prompt
from backend.core.memory import get_history_messages

logger = logging.getLogger("rag_fast")

# -----------------------
# Config (env override)
# -----------------------
# Load .env early if python-dotenv is available.
try:
    from dotenv import load_dotenv
    load_dotenv(override=True)
except Exception:
    pass

OLLAMA_URL = os.getenv("OLLAMA_URL") or os.getenv("OLLAMA_BASE_URL") or "http://localhost:11434"
# Note: EMBED_PROVIDER is set below (after more config) with default "huggingface"
EMBED_FALLBACK_PROVIDER = os.getenv("EMBED_FALLBACK_PROVIDER", "").lower()
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
EMBED_DEVICE = os.getenv("EMBED_DEVICE") or None
_resolved_embed_device: Optional[str] = None
CHAT_MODEL = os.getenv("CHAT_MODEL", "mistral:7b-instruct-q4_K_M")
OLLAMA_KEEP_ALIVE = os.getenv("OLLAMA_KEEP_ALIVE")
RAG_SYSTEM_PROMPT_OVERRIDE = os.getenv("RAG_SYSTEM_PROMPT")
RAG_SYSTEM_PROMPT_PATH = os.getenv("RAG_SYSTEM_PROMPT_PATH")

HISTORY_LIMIT = int(os.getenv("RAG_HISTORY_LIMIT", "6"))

CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "data/chroma")
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "eduquill_knowledge_base")
RESET_ON_DIM_MISMATCH = os.getenv("RAG_RESET_COLLECTION_ON_DIM_MISMATCH", "false").lower() == "true"

TOP_K_DEFAULT = int(os.getenv("RAG_TOP_K", "6"))
MAX_CONTEXT_CHARS = int(os.getenv("RAG_MAX_CONTEXT_CHARS", "12000"))
MAX_CHUNK_CHARS = int(os.getenv("RAG_MAX_CHUNK_CHARS", "0"))
MAX_CHUNK_SENTENCES = int(os.getenv("RAG_MAX_CHUNK_SENTENCES", "0"))
EXTRACT_RELEVANT_SENTENCES = os.getenv("RAG_EXTRACT_SENTENCES", "false").lower() == "true"
STRIP_BOILERPLATE = os.getenv("RAG_STRIP_BOILERPLATE", "false").lower() == "true"

CHUNK_SIZE = int(os.getenv("RAG_CHUNK_SIZE", "900"))
CHUNK_OVERLAP = int(os.getenv("RAG_CHUNK_OVERLAP", "120"))

EMBED_BATCH_SIZE = int(os.getenv("EMBED_BATCH_SIZE", "32"))
EMBED_CACHE_TTL_SEC = int(os.getenv("EMBED_CACHE_TTL_SEC", "600"))
EMBED_CACHE_MAX_ITEMS = int(os.getenv("EMBED_CACHE_MAX_ITEMS", "1024"))

# Embedding provider: "ollama" (requires running Ollama) or "huggingface" (local CPU, no server needed)
EMBED_PROVIDER = os.getenv("EMBED_PROVIDER", "huggingface").lower()
HF_EMBED_MODEL = os.getenv("HF_EMBED_MODEL", "all-MiniLM-L6-v2")

ENABLE_RERANK = os.getenv("RAG_ENABLE_RERANK", "false").lower() == "true"
RERANK_TOP_N = int(os.getenv("RAG_RERANK_TOP_N", "6"))
RERANK_KEEP = int(os.getenv("RAG_RERANK_KEEP", "3"))

# -----------------------
# Ollama options helpers
# -----------------------
def _env_int(name: str) -> Optional[int]:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _env_float(name: str) -> Optional[float]:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def _build_ollama_options() -> Dict:
    opts: Dict = {}

    # Common performance knobs
    num_ctx = _env_int("OLLAMA_NUM_CTX")
    num_predict = _env_int("OLLAMA_NUM_PREDICT")
    num_gpu = _env_int("OLLAMA_NUM_GPU")
    top_k = _env_int("OLLAMA_TOP_K")
    temperature = _env_float("OLLAMA_TEMPERATURE")
    top_p = _env_float("OLLAMA_TOP_P")
    repeat_penalty = _env_float("OLLAMA_REPEAT_PENALTY")

    if num_ctx is not None:
        opts["num_ctx"] = num_ctx
    if num_predict is not None:
        opts["num_predict"] = num_predict
    if num_gpu is not None:
        opts["num_gpu"] = num_gpu
    if top_k is not None:
        opts["top_k"] = top_k
    if temperature is not None:
        opts["temperature"] = temperature
    if top_p is not None:
        opts["top_p"] = top_p
    if repeat_penalty is not None:
        opts["repeat_penalty"] = repeat_penalty

    # Advanced / custom options via JSON
    raw_json = os.getenv("OLLAMA_OPTIONS_JSON")
    if raw_json:
        try:
            parsed = json.loads(raw_json)
            if isinstance(parsed, dict):
                opts.update(parsed)
        except Exception:
            logger.warning("Invalid OLLAMA_OPTIONS_JSON; expected JSON object.")

    return opts


def _normalize_query(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "have", "has", "had",
    "are", "was", "were", "been", "being", "into", "onto", "about", "your",
    "you", "yours", "their", "them", "they", "what", "when", "where", "which",
    "who", "whom", "why", "how", "does", "did", "doing", "can", "could", "should",
    "would", "will", "shall", "may", "might", "than", "then", "there", "here",
    "not", "no", "yes", "but", "or", "if", "in", "on", "at", "by", "of", "to",
    "as", "an", "a", "is", "it", "its", "be", "we", "us", "our", "i", "me",
}


def _query_terms(query: str) -> List[str]:
    terms = re.findall(r"[a-z0-9]+", (query or "").lower())
    return [t for t in terms if len(t) > 2 and t not in _STOPWORDS]


def _strip_boilerplate(text: str) -> str:
    if not text:
        return text
    # Remove duplicate lines and common nav/page artifacts.
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    seen = set()
    kept = []
    for line in lines:
        key = line.lower()
        if key in seen:
            continue
        seen.add(key)
        if re.search(r"\btable of contents\b", key):
            continue
        if re.match(r"^page\s+\d+\b", key):
            continue
        if re.match(r"^\d+\s*/\s*\d+$", key):
            continue
        if re.match(r"^copyright\b", key) or "all rights reserved" in key:
            continue
        kept.append(line)
    return " ".join(kept) if kept else text


def _extract_relevant_sentences(
    text: str,
    query: str,
    max_sentences: Optional[int],
    max_chars: Optional[int],
) -> str:
    if not text:
        return text
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    if not sentences:
        return text[:max_chars] if max_chars else text

    terms = _query_terms(query)
    if not terms:
        picked = sentences[: max_sentences or len(sentences)]
        out = " ".join(picked)
        return out[:max_chars] if max_chars and len(out) > max_chars else out

    def score(sentence: str) -> int:
        s = sentence.lower()
        return sum(1 for t in terms if t in s)

    scored = [(i, s, score(s)) for i, s in enumerate(sentences)]
    # Keep sentences that match any query term; preserve original order.
    matched = [item for item in scored if item[2] > 0]
    if not matched:
        matched = scored

    matched = sorted(matched, key=lambda x: x[0])
    if max_sentences:
        matched = matched[:max_sentences]
    out = " ".join([m[1] for m in matched])
    if max_chars and len(out) > max_chars:
        out = out[:max_chars].rsplit(" ", 1)[0].rstrip()
    return out


def _compact_chunk(
    text: str,
    query: str,
    max_chunk_chars: Optional[int],
    max_chunk_sentences: Optional[int],
    extract_sentences: bool,
    strip_boilerplate: bool,
) -> str:
    cleaned = text or ""
    if strip_boilerplate:
        cleaned = _strip_boilerplate(cleaned)
    if extract_sentences:
        return _extract_relevant_sentences(
            cleaned,
            query,
            max_sentences=max_chunk_sentences or None,
            max_chars=max_chunk_chars or None,
        )

    # If not extracting, still apply sentence/char caps if provided.
    if max_chunk_sentences:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if s.strip()]
        cleaned = " ".join(sentences[:max_chunk_sentences]) if sentences else cleaned
    if max_chunk_chars and len(cleaned) > max_chunk_chars:
        cleaned = cleaned[:max_chunk_chars].rsplit(" ", 1)[0].rstrip()
    return cleaned


def _get_hf_embedder():
    global _hf_embedder
    if _hf_embedder is not None:
        return _hf_embedder
    with _hf_embedder_lock:
        if _hf_embedder is not None:
            return _hf_embedder
        device = EMBED_DEVICE
        global _resolved_embed_device
        if _resolved_embed_device is None:
            if device and device.lower().startswith("cuda"):
                try:
                    import torch
                    if not torch.cuda.is_available():
                        logger.warning("CUDA not available for embeddings; falling back to CPU.")
                        device = "cpu"
                    else:
                        logger.info("CUDA available for embeddings; using %s.", device)
                except Exception:
                    logger.warning("CUDA check failed for embeddings; falling back to CPU.")
                    device = "cpu"
            _resolved_embed_device = device
        from sentence_transformers import SentenceTransformer
        _model_name = HF_EMBED_MODEL if EMBED_PROVIDER in {"hf", "huggingface", "sentence-transformers", "sentence_transformers", "st"} else EMBED_MODEL
        _hf_embedder = SentenceTransformer(_model_name, device=_resolved_embed_device)
        logger.info(
            "Embedding backend initialized: provider=sentence-transformers model=%s device=%s",
            _model_name,
            _resolved_embed_device,
        )
        return _hf_embedder

# -----------------------
# Singleton Chroma
# -----------------------
_client: Optional[chromadb.PersistentClient] = None
_collection = None
_lock = threading.Lock()
_embed_dim_cache: Optional[int] = None
_embed_cache_lock = threading.Lock()
_embed_cache: "OrderedDict[str, Tuple[float, List[float]]]" = OrderedDict()
_http = requests.Session()
_hf_embedder = None
_hf_embedder_lock = threading.Lock()
_hf_embedding_model = None
_hf_lock = threading.Lock()


# NOTE: _get_hf_embedder is defined above (uses SentenceTransformer directly).
# The EmbeddingService wrapper is used elsewhere but not needed here.



def _get_system_prompt() -> str:
    if RAG_SYSTEM_PROMPT_OVERRIDE:
        return RAG_SYSTEM_PROMPT_OVERRIDE
    if RAG_SYSTEM_PROMPT_PATH:
        try:
            with open(RAG_SYSTEM_PROMPT_PATH, "r", encoding="utf-8") as f:
                return f.read()
        except Exception:
            logger.warning("Failed to read RAG_SYSTEM_PROMPT_PATH; using default prompt.")
    return EDUQUILL_SYSTEM_PROMPT


def init_rag() -> float:
    """Initialize Chroma client + collection once. Returns init time in ms."""
    global _client, _collection
    if _collection is not None:
        return 0.0
    start = time.perf_counter()
    with _lock:
        if _collection is not None:
            return 0.0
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
    return (time.perf_counter() - start) * 1000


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
def _embed_texts_hf(texts: List[str]) -> List[List[float]]:
    model = _get_hf_embedder()
    embeddings = model.encode(
        texts,
        batch_size=EMBED_BATCH_SIZE,
        normalize_embeddings=False,
        show_progress_bar=False,
    )
    if isinstance(embeddings, np.ndarray) and embeddings.ndim == 1:
        embeddings = [embeddings]
    return [e.tolist() for e in embeddings]


def _embed_texts_ollama(texts: List[str]) -> List[List[float]]:
    session = _http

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
    resp = session.post(
        f"{OLLAMA_URL}/v1/embeddings",
        json={"model": EMBED_MODEL, "input": texts},
        timeout=120,
    )
    if resp.status_code == 404:
        raise RuntimeError("Ollama embeddings endpoints not available.")
    resp.raise_for_status()
    data = resp.json()
    items = data.get("data", [])
    if not items:
        raise RuntimeError(f"Unexpected /v1/embeddings response: {data}")
    items = sorted(items, key=lambda x: x.get("index", 0))
    return [item.get("embedding") for item in items]


def embed_texts(texts: List[str]) -> List[List[float]]:
    """
    Embed a batch of texts using Ollama embeddings (default) or
    sentence-transformers if configured.
    """
    if not texts:
        return []

    if EMBED_PROVIDER in {"hf", "huggingface", "sentence-transformers", "sentence_transformers", "st"}:
        return _embed_texts_hf(texts)

    try:
        return _embed_texts_ollama(texts)
    except RuntimeError as e:
        if EMBED_FALLBACK_PROVIDER in {"hf", "huggingface", "sentence-transformers", "sentence_transformers", "st"}:
            logger.warning("Falling back to %s embeddings: %s", EMBED_FALLBACK_PROVIDER, e)
            return _embed_texts_hf(texts)
        raise


def embed_query(text: str) -> List[float]:
    """
    Embed a single query with a small in-memory cache.
    """
    if not text:
        return []

    if EMBED_CACHE_TTL_SEC <= 0 or EMBED_CACHE_MAX_ITEMS <= 0:
        embeddings = embed_texts([text])
        if not embeddings:
            raise RuntimeError(
                "Embedding failed: no embeddings returned. "
                "If Ollama embeddings are unavailable, set EMBED_PROVIDER=sentence-transformers "
                "and choose a local model (e.g., BAAI/bge-small-en-v1.5)."
            )
        return embeddings[0]

    key = _normalize_query(text)
    if not key:
        return embed_texts([text])[0]

    now = time.time()
    with _embed_cache_lock:
        cached = _embed_cache.get(key)
        if cached:
            ts, vec = cached
            if now - ts <= EMBED_CACHE_TTL_SEC:
                _embed_cache.move_to_end(key)
                return vec
            del _embed_cache[key]

    embeddings = embed_texts([text])
    if not embeddings:
        raise RuntimeError(
            "Embedding failed: no embeddings returned. "
            "If Ollama embeddings are unavailable, set EMBED_PROVIDER=sentence-transformers "
            "and choose a local model (e.g., BAAI/bge-small-en-v1.5)."
        )
    vec = embeddings[0]
    with _embed_cache_lock:
        _embed_cache[key] = (now, vec)
        _embed_cache.move_to_end(key)
        while len(_embed_cache) > EMBED_CACHE_MAX_ITEMS:
            _embed_cache.popitem(last=False)
    return vec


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
    max_chunk_chars: Optional[int] = None,
    max_chunk_sentences: Optional[int] = None,
    extract_sentences: Optional[bool] = None,
    strip_boilerplate: Optional[bool] = None,
    doc_type: Optional[str] = None,
) -> Tuple[str, List[Dict], Dict[str, float]]:
    """
    Retrieve context for a question (no LLM generation).
    Returns (context_text, sources, timings).

    Args:
        doc_type: If provided, only search documents with this doc_type
                  metadata value (e.g. "course_material").
    """
    timings: Dict[str, float] = {}
    total_start = time.perf_counter()

    # Track one-time Chroma init / embedding-dim checks.
    init_ms = 0.0
    if _collection is None:
        init_ms = init_rag()
    timings["chroma_init_ms"] = init_ms

    # Query embedding
    t0 = time.perf_counter()
    query_emb = embed_query(question)
    timings["query_embedding_ms"] = (time.perf_counter() - t0) * 1000

    # Build optional Chroma where-filter
    where_filter = None
    if doc_type:
        where_filter = {"doc_type": doc_type}

    # Chroma query
    t0 = time.perf_counter()
    collection = _get_collection()
    try:
        query_kwargs = dict(
            query_embeddings=[query_emb],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        if where_filter:
            query_kwargs["where"] = where_filter
        result = collection.query(**query_kwargs)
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
    if max_chunk_chars is None:
        max_chunk_chars = MAX_CHUNK_CHARS or None
    if max_chunk_sentences is None:
        max_chunk_sentences = MAX_CHUNK_SENTENCES or None
    if extract_sentences is None:
        extract_sentences = EXTRACT_RELEVANT_SENTENCES
    if strip_boilerplate is None:
        strip_boilerplate = STRIP_BOILERPLATE

    sources: List[Dict] = []
    context_chunks: List[str] = []
    current_len = 0
    raw_len = 0
    for i, (doc, meta, score) in enumerate(zip(docs, metadatas, distances), start=1):
        if not doc:
            continue
        raw_len += len(doc)
        compacted = _compact_chunk(
            doc,
            question,
            max_chunk_chars=max_chunk_chars,
            max_chunk_sentences=max_chunk_sentences,
            extract_sentences=extract_sentences,
            strip_boilerplate=strip_boilerplate,
        ).strip()
        if not compacted:
            continue
        chunk = f"[Source {i}]\n{compacted}"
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
    timings["context_chars_before"] = float(raw_len)
    timings["context_chars_after"] = float(len(context_text))
    timings["context_chunks"] = float(len(context_chunks))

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
        payload = {"model": model or CHAT_MODEL, "messages": messages, "stream": True}
        options = _build_ollama_options()
        if options:
            payload["options"] = options
        if OLLAMA_KEEP_ALIVE:
            payload["keep_alive"] = OLLAMA_KEEP_ALIVE
        resp = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json=payload,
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
    extra_instruction: Optional[str] = None,
    history_limit: Optional[int] = None,
    provider_type: str = "ollama",
    api_key: Optional[str] = None,
) -> Tuple[str, Dict[str, float]]:
    """
    Generate an answer using the selected LLM provider.
    Supports both Ollama (local) and Groq (cloud).
    Returns (answer, timings).
    """
    timings: Dict[str, float] = {}

    # Build messages (system + history + current)
    messages: List[Dict] = [{"role": "system", "content": _get_system_prompt()}]
    if extra_instruction:
        messages.append({"role": "system", "content": extra_instruction})
    if session_id:
        t_hist = time.perf_counter()
        history = get_history_messages(
            session_id,
            limit=history_limit if history_limit is not None else HISTORY_LIMIT,
        )
        timings["history_retrieval_ms"] = (time.perf_counter() - t_hist) * 1000
        for msg in history:
            role = "assistant" if msg.type == "ai" else "user"
            messages.append({"role": role, "content": msg.content})

    t_prompt = time.perf_counter()
    user_prompt = build_rag_user_prompt(question, context)
    messages.append({"role": "user", "content": user_prompt})
    timings["prompt_build_ms"] = (time.perf_counter() - t_prompt) * 1000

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
    answer_text = "".join(answer_parts)

    # Approximate output speed metrics (token estimate ~ chars/4)
    llm_total_ms = timings.get("llm_total_ms", 0.0) or 0.0
    output_chars = len(answer_text)
    timings["llm_output_chars"] = float(output_chars)
    tokens_est = output_chars / 4.0 if output_chars else 0.0
    timings["llm_output_tokens_est"] = float(tokens_est)
    if llm_total_ms > 0:
        seconds = llm_total_ms / 1000.0
        timings["llm_output_chars_per_sec"] = float(output_chars / seconds)
        timings["llm_output_tokens_per_sec_est"] = float(tokens_est / seconds)

    return answer_text, timings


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


def warmup_ollama() -> None:
    """
    Optional warm-up request to reduce first-request TTFT.
    Controlled by OLLAMA_WARMUP=true.
    """
    if os.getenv("OLLAMA_WARMUP", "false").lower() != "true":
        return
    try:
        payload = {
            "model": CHAT_MODEL,
            "messages": [{"role": "user", "content": "ping"}],
            "stream": False,
        }
        options = _build_ollama_options()
        if options:
            payload["options"] = options
        if OLLAMA_KEEP_ALIVE:
            payload["keep_alive"] = OLLAMA_KEEP_ALIVE
        _http.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=10)
    except Exception as e:
        logger.warning("Ollama warmup failed: %s", e)
