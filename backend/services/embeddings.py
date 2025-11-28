"""
Embedding Service.

This module handles text embedding generation using LangChain's
HuggingFace embeddings integration.
"""

from functools import lru_cache
from typing import List

try:
    from langchain_huggingface import HuggingFaceEmbeddings
except ImportError:
    # Fallback to deprecated version if new package not available
    from langchain_community.embeddings import HuggingFaceEmbeddings


@lru_cache()
def get_embedding_model(model_name: str = "all-MiniLM-L6-v2"):
    """
    Get LangChain HuggingFace embeddings model (cached).
    
    Args:
        model_name: Name of the embedding model to use
        
    Returns:
        HuggingFaceEmbeddings instance
    """
    return HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": False}
    )


class EmbeddingService:
    """Service for generating text embeddings using LangChain."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize embedding service.
        
        Args:
            model_name: Name of the embedding model to use
        """
        self.model_name = model_name
        self.model = get_embedding_model(model_name)
    
    def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        return self.model.embed_query(text)
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        return self.model.embed_documents(texts)
    
    def get_model(self):
        """
        Get the underlying embedding model for use with vector stores.
        
        Returns:
            HuggingFaceEmbeddings instance
        """
        return self.model
