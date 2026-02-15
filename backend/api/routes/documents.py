"""
Document Management API endpoints.

This module handles document upload, processing, and management
for the knowledge base.
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from typing import List, Optional
import uuid
import os
import re

from backend.services.document_processor import ingest_document
from backend.schemas.document import DocumentUploadResponse
from backend.core.auth import get_optional_user
from backend.models.database import User
from backend.services.activity_tracker import track

router = APIRouter(prefix="/documents", tags=["documents"])

# Upload directory
UPLOAD_DIR = "data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def extract_topics_from_text(text: str) -> List[dict]:
    """
    Extract topics/chapters from syllabus text using robust regex + line fallbacks.
    """
    topics: List[dict] = []
    seen_names = set()
    lines = text.split("\n")

    patterns = [
        r"^(?:chapter|chapitre|module|unit|section|week|semaine)\s*[:\-]?\s*(\d+)\s*[:\-.]?\s*(.+)$",
        r"^(?:chapter|chapitre|module|unit|section|week|semaine)\s*[:\-]?\s*(.+)$",
        r"^(\d+(?:\.\d+)*)\s*[\)\.\-:]\s+(.+)$",
        r"^(?:\\u2022|\\-|\\*)\\s+(.+)$",
    ]

    def add_topic(name: str, hours: float = 2.0, difficulty: int = 3) -> None:
        topic_name = re.sub(r"\s+", " ", (name or "").strip())
        if len(topic_name) < 3:
            return
        key = topic_name.lower()
        if key in seen_names:
            return
        seen_names.add(key)
        topics.append(
            {
                "name": topic_name,
                "subject": "General",
                "hours": hours,
                "difficulty": difficulty,
            }
        )

    for raw_line in lines:
        line = re.sub(r"\s+", " ", raw_line).strip()
        if not line:
            continue

        for i, pattern in enumerate(patterns):
            match = re.match(pattern, line, re.IGNORECASE)
            if not match:
                continue

            if i == 0:
                add_topic(f"Chapter {match.group(1)}: {match.group(2)}")
            elif i == 1:
                add_topic(match.group(1))
            elif i == 2:
                add_topic(f"{match.group(1)} {match.group(2)}")
            else:
                add_topic(match.group(1))
            break

    if not topics:
        for raw_line in lines:
            line = re.sub(r"\s+", " ", raw_line).strip()
            if not line:
                continue
            if any(line.lower().startswith(x) for x in ["#", "//", "/*", "note:", "todo:"]):
                continue
            if re.fullmatch(r"[\W_]+", line):
                continue
            if len(line) > 140:
                line = line[:137].rstrip() + "..."
            add_topic(line)
            if len(topics) >= 20:
                break

    if not topics and text.strip():
        snippet = re.sub(r"\s+", " ", text).strip()
        add_topic((snippet[:77] + "...") if len(snippet) > 80 else snippet)

    return topics[:20]


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    user: Optional[User] = Depends(get_optional_user),
):
    """
    Upload a document to the knowledge base.
    
    Supported formats: PDF, TXT, PNG, JPG, JPEG
    
    The document will be:
    1. Saved to the uploads directory
    2. Processed and split into chunks (with OCR if needed)
    3. Embedded and stored in the vector database
    4. Returns extracted text for user verification
    """
    # Validate file type
    filename_lower = file.filename.lower()
    ALLOWED_EXTENSIONS = ('.pdf', '.txt', '.png', '.jpg', '.jpeg')
    if not any(filename_lower.endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=400, 
            detail=f"Supported formats: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Generate unique document ID
    doc_id = str(uuid.uuid4())
    
    # Get file extension
    ext = '.' + filename_lower.rsplit('.', 1)[-1]
    
    # Save file
    save_path = os.path.join(UPLOAD_DIR, f"{doc_id}{ext}")
    
    try:
        with open(save_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Process document (with OCR if needed)
        from backend.services.document_processor import DocumentProcessor
        processor = DocumentProcessor()
        processing_error = None
        extracted_text = ""
        metadata = {}
        ocr_used = False
        try:
            process_result = processor.process_document(save_path)
            extracted_text = process_result.get('text', '')
            metadata = process_result.get('metadata', {})
            ocr_used = metadata.get('ocr_used', False)
        except Exception as e:
            # Keep upload successful even if extraction fails for a malformed file.
            processing_error = str(e)
        
        # Ingest into vector store (only for text-bearing documents)
        chunk_count = 0
        indexing_error = None
        if extracted_text.strip():
            try:
                chunk_count = ingest_document(save_path, doc_id=doc_id, title=file.filename)
            except Exception as e:
                # Keep upload successful even if indexing fails.
                indexing_error = str(e)
                chunk_count = 0
        
        # Extract topics
        extracted_topics = []
        if extracted_text.strip():
            extracted_topics = extract_topics_from_text(extracted_text)
        
        upload_message = f"Document uploaded and indexed successfully ({chunk_count} chunks)"
        if processing_error:
            upload_message = f"Document uploaded but extraction failed: {processing_error}"
        if indexing_error:
            upload_message = f"Document uploaded but indexing failed: {indexing_error}"
        if ocr_used:
            upload_message += " [OCR used]"

        # Track document upload for logged-in students
        if user and user.role == "student":
            topic_names = [t.get("name", "") for t in extracted_topics[:5]] if extracted_topics else []
            track(
                user_id=user.id,
                feature="documents",
                action="upload",
                topic=", ".join(topic_names) if topic_names else file.filename,
                detail={
                    "filename": file.filename,
                    "doc_id": doc_id,
                    "chunks": chunk_count,
                    "topics": topic_names,
                    "ocr_used": ocr_used,
                },
            )

        return DocumentUploadResponse(
            doc_id=doc_id, 
            filename=file.filename,
            message=upload_message,
            topics=extracted_topics,
            chunks_count=chunk_count,
            extracted_text=extracted_text[:3000] if extracted_text else "",
            ocr_used=ocr_used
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

