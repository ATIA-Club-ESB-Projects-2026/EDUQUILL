# EduQuill Development Guide

## Getting Started with Development

This guide will help team members understand the project structure and start implementing features.

## Table of Contents

1. [Project Structure](#project-structure)
2. [Setting Up Development Environment](#setting-up-development-environment)
3. [RAG Pipeline Implementation](#rag-pipeline-implementation)
4. [Agent Development](#agent-development)
5. [API Development](#api-development)
6. [Frontend Development](#frontend-development)
7. [Testing](#testing)
8. [Best Practices](#best-practices)

## Project Structure

```
EduQuill/
├── backend/                    # FastAPI Backend
│   ├── main.py                # Application entry point
│   ├── api/                   # API endpoints
│   │   └── routes/           # Individual route modules
│   ├── agents/               # AI Agent implementations
│   │   ├── base_agent.py    # Base agent class
│   │   ├── rag_agent.py     # RAG chatbot agent
│   │   ├── quiz_agent.py    # Quiz generation agent
│   │   └── ...              # Other agents
│   ├── services/             # Business logic
│   │   ├── document_processor.py
│   │   ├── chunking.py
│   │   ├── embeddings.py
│   │   ├── vector_store.py
│   │   └── retrieval.py
│   ├── core/                 # Core utilities
│   │   ├── config.py        # Configuration management
│   │   ├── llm_manager.py   # LLM integration
│   │   ├── memory.py        # Conversation memory
│   │   ├── prompts.py       # Prompt templates
│   │   └── auth.py          # Authentication
│   └── schemas/              # Pydantic models
│
├── frontend/                  # Streamlit Frontend
│   ├── app.py                # Main application
│   ├── pages/                # Application pages
│   ├── components/           # Reusable components
│   └── utils/                # Utility functions
│
├── data/                     # Data directory
│   ├── uploads/             # Uploaded documents
│   ├── vector_store/        # Vector database
│   └── models/              # Downloaded models
│
└── docs/                     # Documentation
```

## Setting Up Development Environment

### 1. Clone the Repository

```bash
git clone https://github.com/thecr0wm4n/EduQuill.git
cd EduQuill
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Install Dependencies

```bash
# Backend
cd backend
pip install -r requirements.txt

# Frontend
cd ../frontend
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your configuration:

```bash
cp .env.example .env
```

Edit `.env` with your settings (API keys, model choices, etc.)

### 5. Set Up LLM

#### Option A: Local with Ollama
```bash
# Install Ollama from https://ollama.ai
ollama pull llama3.1
ollama pull mistral
```

#### Option B: Cloud with Groq
1. Get API key from https://console.groq.com
2. Add to `.env`: `GROQ_API_KEY=your_key_here`

### 6. Initialize Vector Store

The vector store will be automatically created on first document upload.

## RAG Pipeline Implementation

### Step 1: Document Processing

File: `backend/services/document_processor.py`

**Tasks:**
- Implement PDF text extraction using PyPDF2
- Implement DOCX text extraction using python-docx
- Add text cleaning and preprocessing
- Extract and store metadata

**Example:**
```python
import PyPDF2
import docx

def extract_text_from_pdf(file_path: str) -> str:
    with open(file_path, 'rb') as file:
        reader = PyPDF2.PdfReader(file)
        text = ""
        for page in reader.pages:
            text += page.extract_text()
    return text
```

### Step 2: Text Chunking

File: `backend/services/chunking.py`

**Tasks:**
- Implement recursive character text splitting
- Add overlap between chunks for context
- Preserve metadata in chunks
- Optimize chunk boundaries

**Example:**
```python
from langchain.text_splitter import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    separators=["\n\n", "\n", " ", ""]
)
chunks = splitter.split_text(text)
```

### Step 3: Embeddings Generation

File: `backend/services/embeddings.py`

**Tasks:**
- Initialize embedding model (sentence-transformers)
- Implement batch embedding for efficiency
- Add caching for repeated texts
- Handle errors gracefully

**Example:**
```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('all-MiniLM-L6-v2')
embeddings = model.encode(texts, batch_size=32)
```

### Step 4: Vector Store

File: `backend/services/vector_store.py`

**Tasks:**
- Initialize ChromaDB or FAISS
- Implement document addition with embeddings
- Implement similarity search
- Add metadata filtering

**Example:**
```python
import chromadb

client = chromadb.Client()
collection = client.create_collection("eduquill_kb")
collection.add(
    documents=texts,
    embeddings=embeddings,
    metadatas=metadatas,
    ids=ids
)
```

### Step 5: Retrieval Service

File: `backend/services/retrieval.py`

**Tasks:**
- Implement query embedding
- Retrieve top-k similar documents
- Add reranking for better results
- Format results for LLM

**Example:**
```python
async def retrieve(query: str, k: int = 5):
    query_embedding = embedding_service.embed_text(query)
    results = vector_store.similarity_search(
        query_embedding, 
        k=k
    )
    return results
```

## Agent Development

### Base Agent

File: `backend/agents/base_agent.py`

All agents should inherit from `BaseAgent` class.

### RAG Agent

File: `backend/agents/rag_agent.py`

**Implementation Steps:**
1. Initialize with LLM and retrieval service
2. Implement query processing
3. Retrieve relevant context
4. Construct prompt with context
5. Generate response
6. Extract sources
7. Update conversation memory

### Quiz Agent

File: `backend/agents/quiz_agent.py`

**Implementation Steps:**
1. Retrieve relevant content for topic
2. Construct quiz generation prompt
3. Generate questions using LLM
4. Parse and validate questions
5. Generate answer keys
6. Format as quiz object

## API Development

### Creating New Endpoints

1. Create route file in `backend/api/routes/`
2. Define FastAPI router
3. Add route functions with proper schemas
4. Implement error handling
5. Add to main.py

**Example:**
```python
from fastapi import APIRouter, HTTPException
from backend.schemas.chat import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("/message", response_model=ChatResponse)
async def send_message(request: ChatRequest):
    try:
        # Implementation
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

### Testing API

1. Start backend: `uvicorn main:app --reload`
2. Access API docs: http://localhost:8000/docs
3. Test endpoints interactively

## Frontend Development

### Creating Pages

1. Create new file in `frontend/pages/`
2. Import Streamlit and utilities
3. Implement page layout
4. Add API integration
5. Handle user interactions

**Example:**
```python
import streamlit as st
from frontend.utils.api_client import APIClient

st.title("My Page")

# Add your UI components
user_input = st.text_input("Enter something")

if st.button("Submit"):
    # Call API
    client = APIClient()
    result = client.some_api_call(user_input)
    st.write(result)
```

### Running Frontend

```bash
cd frontend
streamlit run app.py
```

Access at: http://localhost:8501

## Testing

### Backend Tests

```bash
cd backend
pytest tests/
```

### Writing Tests

```python
import pytest
from backend.services.retrieval import RetrievalService

def test_retrieval():
    service = RetrievalService()
    results = service.retrieve("test query")
    assert len(results) > 0
```

## Best Practices

### Code Style

1. Follow PEP 8 for Python
2. Use type hints
3. Write docstrings for functions
4. Keep functions small and focused
5. Use meaningful variable names

### Git Workflow

```bash
# Create feature branch
git checkout -b feature/your-feature

# Make changes and commit
git add .
git commit -m "feat: implement feature"

# Push to remote
git push origin feature/your-feature

# Create pull request on GitHub
```

### Commit Messages

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation
- `refactor:` Code refactoring
- `test:` Adding tests
- `chore:` Maintenance

### Error Handling

Always handle errors gracefully:

```python
try:
    # Your code
    result = some_function()
except SpecificException as e:
    logger.error(f"Error: {e}")
    # Handle appropriately
except Exception as e:
    logger.error(f"Unexpected error: {e}")
    raise
```

### Logging

Use logging instead of print:

```python
import logging

logger = logging.getLogger(__name__)
logger.info("Starting process")
logger.error("Error occurred", exc_info=True)
```

## Common Issues and Solutions

### Issue: Import errors
**Solution:** Make sure virtual environment is activated and dependencies installed

### Issue: API connection failed
**Solution:** Check if backend is running on correct port

### Issue: Embeddings slow
**Solution:** Use batch processing and consider GPU acceleration

### Issue: Out of memory
**Solution:** Reduce batch size, optimize chunk size

## Getting Help

1. Check existing documentation
2. Search GitHub issues
3. Ask in team chat
4. Create GitHub issue with details

## Resources

- FastAPI: https://fastapi.tiangolo.com
- Streamlit: https://streamlit.io
- LangChain: https://python.langchain.com
- ChromaDB: https://www.trychroma.com
- Ollama: https://ollama.ai

## Next Steps

1. Read through the codebase
2. Set up your development environment
3. Start with a small task
4. Ask questions when stuck
5. Submit your first PR!

Good luck and happy coding! 🚀
