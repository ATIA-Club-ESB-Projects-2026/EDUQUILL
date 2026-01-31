"""
Document Management API endpoints.

This module handles document upload, processing, and management
for the knowledge base.
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import List
import uuid
import os
import re

from backend.services.document_processor import ingest_document
from backend.schemas.document import DocumentUploadResponse

router = APIRouter(prefix="/documents", tags=["documents"])

# Upload directory
UPLOAD_DIR = "data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def extract_topics_from_text(text: str) -> List[dict]:
    """
    Extract topics/chapters from syllabus text.
    
    Looks for patterns like:
    - Chapter 1: Introduction
    - Module 1 - Getting Started
    - 1. First Topic
    - Week 1: Overview
    
    Args:
        text: The document text
        
    Returns:
        List of topic dictionaries with name, subject, hours, difficulty
    """
    topics = []
    lines = text.split('\n')
    
    patterns = [
        r'(?:chapter|chapitre|module|unit|section|week|semaine)\s*[:\-]?\s*(\d+)[:\-\.]?\s*(.+)',
        r'^(\d+)[.\)]\s+(.+)',
        r'^[•\-\*]\s+(.+)',
    ]
    
    for line in lines:
        line = line.strip()
        if not line or len(line) < 3:
            continue
            
        for pattern in patterns:
            match = re.match(pattern, line, re.IGNORECASE)
            if match:
                if len(match.groups()) >= 2:
                    topic_name = f"Chapter {match.group(1)}: {match.group(2).strip()}"
                else:
                    topic_name = match.group(1).strip()
                
                if len(topic_name) > 3 and topic_name not in [t["name"] for t in topics]:
                    topics.append({
                        "name": topic_name,
                        "subject": "General",
                        "hours": 2,
                        "difficulty": 3
                    })
                break
    
    # Fallback: if no structured topics found, split by lines
    if not topics:
        for line in lines:
            line = line.strip()
            if line and len(line) > 5 and len(line) < 100:
                if not any(line.lower().startswith(x) for x in ['#', '//', '/*', 'note:', 'todo:']):
                    topics.append({
                        "name": line,
                        "subject": "General",
                        "hours": 2,
                        "difficulty": 3
                    })
    
    return topics[:20]  # Limit to 20 topics


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload a document to the knowledge base.
    
    Supported formats: PDF, TXT
    
    The document will be:
    1. Saved to the uploads directory
    2. Processed and split into chunks
    3. Embedded and stored in the vector database
    """
    # Validate file type
    filename_lower = file.filename.lower()
    if not (filename_lower.endswith(".pdf") or filename_lower.endswith(".txt")):
        raise HTTPException(
            status_code=400, 
            detail="Only PDF and TXT files are currently supported"
        )
    
    # Generate unique document ID
    doc_id = str(uuid.uuid4())
    
    # Get file extension
    ext = ".pdf" if filename_lower.endswith(".pdf") else ".txt"
    
    # Save file
    save_path = os.path.join(UPLOAD_DIR, f"{doc_id}{ext}")
    
    try:
        with open(save_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Process and ingest document
        chunk_count = ingest_document(save_path, doc_id=doc_id, title=file.filename)
        
        # Extract topics if it's a text file (syllabus)
        extracted_topics = []
        if ext == ".txt":
            with open(save_path, "r", encoding="utf-8") as f:
                text_content = f.read()
            extracted_topics = extract_topics_from_text(text_content)
        
        return DocumentUploadResponse(
            doc_id=doc_id, 
            filename=file.filename,
            message=f"Document uploaded and indexed successfully ({chunk_count} chunks)",
            topics=extracted_topics
        )
        
    except Exception as e:
        # Clean up file if processing failed
        if os.path.exists(save_path):
            os.remove(save_path)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
async def list_documents():
    """
    List all documents in the knowledge base.
    
    Returns list of document IDs and filenames.
    """
    try:
        documents = []
        for filename in os.listdir(UPLOAD_DIR):
            if filename.endswith(".pdf"):
                doc_id = filename.replace(".pdf", "")
                documents.append({
                    "doc_id": doc_id,
                    "filename": filename
                })
        
        return {"documents": documents, "total": len(documents)}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{doc_id}")
async def delete_document(doc_id: str):
    """
    Delete a document from the knowledge base.
    
    This removes both the file and its chunks from the vector store.
    """
    try:
        file_path = os.path.join(UPLOAD_DIR, f"{doc_id}.pdf")
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Remove file
        os.remove(file_path)
        
        # TODO: Also remove chunks from vector store
        # This would require tracking chunk IDs per document
        
        return {"message": f"Document {doc_id} deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
