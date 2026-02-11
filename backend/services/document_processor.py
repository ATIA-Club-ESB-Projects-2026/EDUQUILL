"""
Document Processor Service.

This module handles document upload, text extraction, and preprocessing
for various file formats using LangChain loaders.
Includes OCR fallback for scanned/image-based PDFs via PyMuPDF + Tesseract.
"""

import logging
from typing import List, Dict
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader

try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from langchain.text_splitter import RecursiveCharacterTextSplitter

# OCR dependencies — prefer PaddleOCR over Tesseract
PADDLE_OCR_AVAILABLE = False
TESSERACT_AVAILABLE = False

try:
    from paddleocr import PaddleOCR as _PaddleOCR
    PADDLE_OCR_AVAILABLE = True
except ImportError:
    pass

try:
    import fitz  # PyMuPDF
    import pytesseract
    from PIL import Image
    import io
    TESSERACT_AVAILABLE = True
except ImportError:
    pass

OCR_AVAILABLE = PADDLE_OCR_AVAILABLE or TESSERACT_AVAILABLE

# Lazy-init singleton for PaddleOCR (heavy model load)
_paddle_ocr_instance = None

def _get_paddle_ocr():
    global _paddle_ocr_instance
    if _paddle_ocr_instance is None:
        _paddle_ocr_instance = _PaddleOCR(
            lang='fr',
            show_log=False,
            use_angle_cls=True,
        )
    return _paddle_ocr_instance

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Service for processing uploaded documents."""
    
    def __init__(self):
        """Initialize document processor."""
        self.supported_formats = ['pdf', 'txt', 'md', 'png', 'jpg', 'jpeg']
    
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
        elif file_type in ['png', 'jpg', 'jpeg']:
            return self._process_image(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")

    def _process_image(self, file_path: str) -> Dict:
        """
        Process an image file using OCR.
        Prefers PaddleOCR (better for tables/schedules), falls back to Tesseract.
        
        Args:
            file_path: Path to image file
            
        Returns:
            Dictionary with text and metadata
        """
        if not OCR_AVAILABLE:
            return {
                'text': '',
                'documents': None,
                'metadata': {
                    'filename': Path(file_path).name,
                    'file_type': 'image',
                    'num_pages': 1,
                    'ocr_used': False,
                    'error': 'OCR not available (install paddleocr or pytesseract)'
                }
            }
        
        text = ''
        ocr_engine = 'none'
        
        # Try PaddleOCR first (much better for tables & schedules)
        if PADDLE_OCR_AVAILABLE:
            try:
                ocr = _get_paddle_ocr()
                result = ocr.ocr(file_path, cls=True)
                lines = []
                if result and result[0]:
                    for line in result[0]:
                        if line and len(line) >= 2:
                            lines.append(line[1][0])
                text = '\n'.join(lines)
                ocr_engine = 'paddleocr'
                logger.info(f"PaddleOCR extracted {len(text)} chars from image '{Path(file_path).name}'")
            except Exception as e:
                logger.warning(f"PaddleOCR failed: {e}, falling back to Tesseract")
                text = ''
        
        # Fallback to Tesseract
        if not text and TESSERACT_AVAILABLE:
            from PIL import Image
            image = Image.open(file_path)
            try:
                text = pytesseract.image_to_string(image, lang='fra+eng')
            except Exception:
                text = pytesseract.image_to_string(image, lang='eng')
            ocr_engine = 'tesseract'
            logger.info(f"Tesseract extracted {len(text)} chars from image '{Path(file_path).name}'")
        
        return {
            'text': text,
            'documents': None,
            'metadata': {
                'filename': Path(file_path).name,
                'file_type': 'image',
                'num_pages': 1,
                'ocr_used': True,
                'ocr_engine': ocr_engine
            }
        }
    
    def _process_pdf(self, file_path: str) -> Dict:
        """
        Process PDF file using LangChain PyPDFLoader with OCR fallback.
        
        First attempts standard text extraction. If the extracted text is
        too short (likely a scanned PDF), falls back to OCR using
        PyMuPDF + Tesseract.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Dictionary with text and metadata
        """
        loader = PyPDFLoader(file_path)
        documents = loader.load()
        
        # Combine all pages
        full_text = "\n\n".join([doc.page_content for doc in documents])
        
        # Check if text extraction yielded meaningful content
        used_ocr = False
        if len(full_text.strip()) < 50 and OCR_AVAILABLE:
            logger.info(f"Standard extraction yielded little text for '{Path(file_path).name}', falling back to OCR...")
            ocr_text, ocr_documents = self._ocr_pdf(file_path)
            if ocr_text.strip():
                full_text = ocr_text
                documents = ocr_documents
                used_ocr = True
        
        return {
            'text': full_text,
            'documents': documents,
            'metadata': {
                'filename': Path(file_path).name,
                'file_type': 'pdf',
                'num_pages': len(documents),
                'ocr_used': used_ocr
            }
        }

    def _ocr_pdf(self, file_path: str) -> tuple:
        """
        Extract text from a PDF using OCR.
        Prefers PaddleOCR (better for tables), falls back to PyMuPDF + Tesseract.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Tuple of (full_text, list of LangChain Documents)
        """
        from langchain_core.documents import Document
        
        # Try PaddleOCR first (handles multi-page PDFs natively)
        if PADDLE_OCR_AVAILABLE:
            try:
                ocr = _get_paddle_ocr()
                result = ocr.ocr(file_path, cls=True)
                ocr_documents = []
                page_texts = []
                
                if result:
                    for page_num, page_result in enumerate(result):
                        lines = []
                        if page_result:
                            for line in page_result:
                                if line and len(line) >= 2:
                                    lines.append(line[1][0])
                        page_text = '\n'.join(lines)
                        page_texts.append(page_text)
                        ocr_documents.append(
                            Document(
                                page_content=page_text,
                                metadata={"source": file_path, "page": page_num, "ocr": True, "ocr_engine": "paddleocr"}
                            )
                        )
                
                full_text = "\n\n".join(page_texts)
                logger.info(f"PaddleOCR extracted {len(full_text)} chars from {len(page_texts)} pages")
                return full_text, ocr_documents
            except Exception as e:
                logger.warning(f"PaddleOCR failed on PDF: {e}, falling back to Tesseract")
        
        # Fallback to PyMuPDF + Tesseract
        if not TESSERACT_AVAILABLE:
            return "", []
        
        doc = fitz.open(file_path)
        ocr_documents = []
        page_texts = []
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            pix = page.get_pixmap(dpi=300)
            img_data = pix.tobytes("png")
            image = Image.open(io.BytesIO(img_data))
            
            try:
                page_text = pytesseract.image_to_string(image, lang='fra+eng')
            except Exception:
                page_text = pytesseract.image_to_string(image, lang='eng')
            
            page_texts.append(page_text)
            ocr_documents.append(
                Document(
                    page_content=page_text,
                    metadata={"source": file_path, "page": page_num, "ocr": True, "ocr_engine": "tesseract"}
                )
            )
        
        doc.close()
        full_text = "\n\n".join(page_texts)
        logger.info(f"Tesseract OCR extracted {len(full_text)} chars from {len(page_texts)} pages")
        return full_text, ocr_documents
    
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
            # Use process_document which includes OCR fallback
            result = self._process_pdf(file_path)
            documents = result['documents']
        elif file_type in ['txt', 'md']:
            # For text files, create document manually
            from langchain_core.documents import Document
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            documents = [Document(page_content=text, metadata={"source": file_path})]
        elif file_type in ['png', 'jpg', 'jpeg']:
            # For image files, use OCR to extract text then create document
            from langchain_core.documents import Document
            result = self._process_image(file_path)
            text = result.get('text', '')
            documents = [Document(page_content=text, metadata={"source": file_path, "ocr": True})]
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
