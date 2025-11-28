"""
Vector Store Service.

This module manages the ChromaDB vector database for storing and retrieving
document embeddings using LangChain integration.
"""

from typing import List, Dict, Optional
from langchain_chroma import Chroma
from langchain_core.documents import Document

from backend.services.embeddings import get_embedding_model


class VectorStore:
    """Service for managing ChromaDB vector database with LangChain."""
    
    def __init__(
        self, 
        collection_name: str = "eduquill_knowledge_base",
        persist_directory: str = "data/chroma"
    ):
        """
        Initialize LangChain Chroma vector store.
        
        Args:
            collection_name: Name of the collection to use
            persist_directory: Directory to persist the vector store
        """
        self.collection_name = collection_name
        self.persist_directory = persist_directory
        
        # Get embedding model
        embeddings = get_embedding_model()
        
        # Initialize Chroma with LangChain
        self.vectorstore = Chroma(
            collection_name=collection_name,
            embedding_function=embeddings,
            persist_directory=persist_directory
        )
    
    def add_documents(
        self,
        texts: List[str],
        metadatas: List[Dict],
        ids: List[str]
    ) -> None:
        """
        Add documents with embeddings to the vector store.
        
        Args:
            texts: List of text chunks
            metadatas: List of metadata dictionaries
            ids: List of unique IDs for each document
        """
        # Create LangChain Document objects
        documents = []
        for text, meta in zip(texts, metadatas):
            documents.append(
                Document(
                    page_content=text,
                    metadata=meta
                )
            )
        
        # Add documents to vectorstore with IDs
        # Persistence is automatic when persist_directory is provided
        self.vectorstore.add_documents(documents, ids=ids)
    
    def add_chunks(
        self, 
        doc_id: str, 
        chunks: List[str], 
        metadatas: List[Dict]
    ) -> None:
        """
        Add document chunks to the vector store.
        
        Args:
            doc_id: Document ID
            chunks: List of text chunks
            metadatas: List of metadata dictionaries
        """
        # Create LangChain Document objects with unique IDs
        documents = []
        ids = []
        
        for i, (chunk, meta) in enumerate(zip(chunks, metadatas)):
            chunk_id = f"{doc_id}_{i}"
            documents.append(
                Document(
                    page_content=chunk,
                    metadata={**meta, "doc_id": doc_id}
                )
            )
            ids.append(chunk_id)
        
        # Add documents to vectorstore with IDs
        self.vectorstore.add_documents(documents, ids=ids)
    
    def similarity_search(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict] = None
    ) -> Dict:
        """
        Search for similar documents.
        
        Args:
            query: Query text
            k: Number of results to return
            filter: Optional metadata filter
            
        Returns:
            Dictionary with documents, metadatas, and scores
        """
        # Use similarity_search_with_score to get scores
        if filter:
            results = self.vectorstore.similarity_search_with_score(
                query, k=k, filter=filter
            )
        else:
            results = self.vectorstore.similarity_search_with_score(query, k=k)
        
        # Format results to match expected structure
        docs = []
        metadatas = []
        distances = []
        
        for doc, score in results:
            docs.append(doc.page_content)
            metadatas.append(doc.metadata)
            # Convert similarity score to distance (lower is better)
            distances.append(float(score))
        
        return {
            "documents": [docs],
            "metadatas": [metadatas],
            "distances": [distances],
        }
    
    def query(self, query: str, top_k: int = 5) -> Dict:
        """
        Query the vector store (alias for similarity_search).
        
        Args:
            query: Query text
            top_k: Number of results to return
            
        Returns:
            Dictionary with documents, metadatas, and scores
        """
        return self.similarity_search(query, k=top_k)
    
    def as_retriever(self, k: int = 5):
        """
        Get a LangChain retriever for use in chains.
        
        Args:
            k: Number of documents to retrieve
            
        Returns:
            LangChain retriever instance
        """
        return self.vectorstore.as_retriever(search_kwargs={"k": k})
    
    def delete_documents(self, ids: List[str]) -> None:
        """
        Delete documents by their IDs.
        
        Args:
            ids: List of document IDs to delete
        """
        self.vectorstore.delete(ids=ids)
    
    def get_collection_stats(self) -> Dict:
        """
        Get statistics about the collection.
        
        Returns:
            Dictionary with collection statistics
        """
        return {
            "collection_name": self.collection_name,
            "persist_directory": self.persist_directory
        }
