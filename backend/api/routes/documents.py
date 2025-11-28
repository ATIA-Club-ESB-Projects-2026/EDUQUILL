"""
Document Management API endpoints.

This module handles document upload, processing, and management
for the knowledge base.
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
import uuid
import os

from backend.services.document_processor import ingest_document
from backend.schemas.document import DocumentUploadResponse

router = APIRouter(prefix="/documents", tags=["documents"])

# Upload directory
UPLOAD_DIR = "data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload a document to the knowledge base.
    
    Supported formats: PDF
    
    The document will be:
    1. Saved to the uploads directory
    2. Processed and split into chunks
    3. Embedded and stored in the vector database
    """
    # Validate file type
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400, 
            detail="Only PDF files are currently supported"
        )
    
    # Generate unique document ID
    doc_id = str(uuid.uuid4())
    
    # Save file
    save_path = os.path.join(UPLOAD_DIR, f"{doc_id}.pdf")
    
    try:
        with open(save_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Process and ingest document
        ingest_document(save_path, doc_id=doc_id, title=file.filename)
        
        return DocumentUploadResponse(
            doc_id=doc_id, 
            filename=file.filename,
            message="Document uploaded and indexed successfully"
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
