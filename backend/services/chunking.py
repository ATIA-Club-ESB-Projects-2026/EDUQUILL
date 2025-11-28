"""
Text Chunking Service.

This module implements text chunking strategies using LangChain's
text splitters for splitting documents into manageable pieces for embedding.
"""

from typing import List, Dict, Optional

try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from langchain.text_splitter import RecursiveCharacterTextSplitter


class TextChunker:
    """Service for chunking text documents using LangChain."""
    
    def __init__(
        self, 
        chunk_size: int = 400, 
        chunk_overlap: int = 50
    ):
        """
        Initialize text chunker.
        
        Args:
            chunk_size: Size of each chunk in characters
            chunk_overlap: Overlap between consecutive chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # Initialize LangChain text splitter
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
    
    def chunk_text(
        self, 
        text: str, 
        metadata: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Chunk text into smaller pieces.
        
        Args:
            text: Text to chunk
            metadata: Metadata to attach to chunks
            
        Returns:
            List of chunks with metadata
        """
        # Split text into chunks
        chunks = self.splitter.split_text(text)
        
        # Create chunk objects with metadata
        result = []
        base_metadata = metadata or {}
        
        for i, chunk in enumerate(chunks):
            chunk_data = {
                "text": chunk,
                "chunk_index": i,
                "metadata": {
                    **base_metadata,
                    "chunk_index": i,
                    "total_chunks": len(chunks)
                }
            }
            result.append(chunk_data)
        
        return result
    
    def chunk_documents(
        self, 
        documents: List[Dict]
    ) -> List[Dict]:
        """
        Chunk multiple documents.
        
        Args:
            documents: List of documents with 'text' and 'metadata' keys
            
        Returns:
            List of all chunks from all documents
        """
        all_chunks = []
        
        for doc in documents:
            text = doc.get("text", "")
            metadata = doc.get("metadata", {})
            chunks = self.chunk_text(text, metadata)
            all_chunks.extend(chunks)
        
        return all_chunks
    
    def get_chunks_from_langchain_docs(self, documents) -> List[str]:
        """
        Split LangChain document objects and return chunk texts.
        
        Args:
            documents: List of LangChain Document objects
            
        Returns:
            List of chunk text strings
        """
        chunks = self.splitter.split_documents(documents)
        return [chunk.page_content for chunk in chunks]
