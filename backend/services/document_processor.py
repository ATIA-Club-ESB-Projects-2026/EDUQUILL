"""
Document Processor Service.

This module handles document upload, text extraction, and preprocessing
for various file formats using LangChain loaders.
"""

from typing import List, Dict
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader

try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from langchain.text_splitter import RecursiveCharacterTextSplitter


class DocumentProcessor:
    """Service for processing uploaded documents."""
    
    def __init__(self):
        """Initialize document processor."""
        self.supported_formats = ['pdf', 'txt', 'md']
    
    def process_document(self, file_path: str) -> Dict:
        """
        Process a document and extract text.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Dictionary containing text and metadata
        """
        path = Path(file_path)
        file_type = path.suffix.lower().lstrip('.')
        
        if file_type == 'pdf':
            return self._process_pdf(file_path)
        elif file_type in ['txt', 'md']:
            return self._process_text(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
    
    def _process_pdf(self, file_path: str) -> Dict:
        """
        Process PDF file using LangChain PyPDFLoader.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Dictionary with text and metadata
        """
        loader = PyPDFLoader(file_path)
        documents = loader.load()
        
        # Combine all pages
        full_text = "\n\n".join([doc.page_content for doc in documents])
        
        return {
            'text': full_text,
            'documents': documents,
            'metadata': {
                'filename': Path(file_path).name,
                'file_type': 'pdf',
                'num_pages': len(documents)
            }
        }
    
    def _process_text(self, file_path: str) -> Dict:
        """
        Process plain text file.
        
        Args:
            file_path: Path to text file
            
        Returns:
            Dictionary with text and metadata
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        return {
            'text': text,
            'documents': None,
            'metadata': {
                'filename': Path(file_path).name,
                'file_type': Path(file_path).suffix.lower().lstrip('.'),
                'num_pages': 1
            }
        }
    
    def pdf_to_chunks(
        self, 
        file_path: str, 
        chunk_size: int = 400, 
        overlap: int = 50
    ) -> List[str]:
        """
        Load PDF or text file and split into chunks using LangChain.
        
        Args:
            file_path: Path to PDF or text file
            chunk_size: Size of each chunk
            overlap: Overlap between chunks
            
        Returns:
            List of text chunks
        """
        path = Path(file_path)
        file_type = path.suffix.lower().lstrip('.')
        
        if file_type == 'pdf':
            loader = PyPDFLoader(file_path)
            documents = loader.load()
        elif file_type in ['txt', 'md']:
            # For text files, create document manually
            from langchain_core.documents import Document
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            documents = [Document(page_content=text, metadata={"source": file_path})]
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
        
        # Use LangChain's RecursiveCharacterTextSplitter
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        chunks = text_splitter.split_documents(documents)
        return [chunk.page_content for chunk in chunks]


def ingest_document(file_path: str, doc_id: str, title: str) -> int:
    """
    Ingest document into vector store.
    
    This is a convenience function that processes a document and
    adds it to the vector store.
    
    Args:
        file_path: Path to the document file
        doc_id: Unique document ID
        title: Document title
        
    Returns:
        Number of chunks created
    """
    from backend.services.vector_store import VectorStore
    
    processor = DocumentProcessor()
    chunks = processor.pdf_to_chunks(file_path)
    
    # Prepare metadatas
    metadatas: List[Dict] = [
        {"doc_id": doc_id, "title": title, "chunk_index": i}
        for i in range(len(chunks))
    ]
    
    # Add to vector store
    store = VectorStore()
    store.add_chunks(doc_id=doc_id, chunks=chunks, metadatas=metadatas)
    
    return len(chunks)
