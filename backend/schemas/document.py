"""
Document Schemas.

Pydantic models for document-related data validation.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class DocumentType(str, Enum):
    """Document type enumeration."""
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    HTML = "html"
    MD = "md"


class DocumentUploadResponse(BaseModel):
    """Schema for document upload response."""
    doc_id: str = Field(..., description="Unique document ID")
    filename: str = Field(..., description="Original filename")
    message: str = Field(default="Document uploaded successfully", description="Status message")
    topics: Optional[List[dict]] = Field(default=None, description="Extracted topics/chapters from syllabus")
    chunks_count: int = Field(default=0, description="Number of chunks indexed")
    extracted_text: str = Field(default="", description="Extracted text for user verification")
    ocr_used: bool = Field(default=False, description="Whether OCR was used for extraction")


class DocumentMetadata(BaseModel):
    """Schema for document metadata."""
    title: Optional[str] = None
    author: Optional[str] = None
    subject: Optional[str] = None
    keywords: Optional[List[str]] = []
    num_pages: Optional[int] = None
    file_size: Optional[int] = None
    file_type: Optional[str] = None


class Document(BaseModel):
    """Schema for a document."""
    document_id: str = Field(..., description="Unique document ID")
    filename: str = Field(..., description="Original filename")
    file_path: Optional[str] = Field(None, description="Path to stored file")
    metadata: Optional[DocumentMetadata] = None
    category: Optional[str] = None
    tags: List[str] = []
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    processed: bool = Field(default=False, description="Whether document has been processed")
    num_chunks: Optional[int] = Field(None, description="Number of chunks created")


class DocumentChunk(BaseModel):
    """Schema for a document chunk."""
    chunk_id: str = Field(..., description="Unique chunk ID")
    document_id: str = Field(..., description="Parent document ID")
    text: str = Field(..., description="Chunk text content")
    chunk_index: int = Field(..., description="Index of chunk in document")
    metadata: Optional[dict] = None


class DocumentList(BaseModel):
    """Schema for list of documents."""
    documents: List[Document] = []
    total: int = 0
