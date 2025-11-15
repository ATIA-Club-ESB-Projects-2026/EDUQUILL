# 🔧 EduQuill Complete Implementation Guide

## Table of Contents

1. [RAG Pipeline Implementation](#1-rag-pipeline-implementation)
2. [LLM Integration](#2-llm-integration)
3. [Conversation Memory](#3-conversation-memory)
4. [RAG Agent](#4-rag-agent)
5. [Quiz Generation System](#5-quiz-generation-system)
6. [Assessment System](#6-assessment-system)
7. [Study Plan Generator](#7-study-plan-generator)
8. [Recommendation System](#8-recommendation-system)
9. [Voice Assistant](#9-voice-assistant)
10. [Translation System](#10-translation-system)
11. [API Integration](#11-api-integration)
12. [Frontend Implementation](#12-frontend-implementation)

---

## 1. RAG Pipeline Implementation

The RAG (Retrieval-Augmented Generation) pipeline is the **foundation** of EduQuill. It enables the chatbot to answer questions based on course materials.

### 1.1 Overview

**Flow**: Document Upload → Processing → Chunking → Embedding → Vector Store → Retrieval → Generation

**Files Involved**:
```
backend/services/
├── document_processor.py    # Step 1: Extract text from files
├── chunking.py              # Step 2: Split text into chunks
├── embeddings.py            # Step 3: Generate embeddings
├── vector_store.py          # Step 4: Store and search
└── retrieval.py             # Step 5: Retrieve relevant docs
```

### 1.2 Step 1: Document Processing

**File**: `backend/services/document_processor.py`

**Purpose**: Extract text from various file formats (PDF, DOCX, TXT)

**What to implement**:

```python
# Required imports
import PyPDF2
import docx
from pathlib import Path
from typing import Dict

class DocumentProcessor:
    def __init__(self):
        self.supported_formats = ['pdf', 'docx', 'txt', 'md']
    
    async def process_document(self, file_path: str) -> Dict:
        """
        Main processing function.
        
        Returns: {
            'text': str,
            'metadata': {
                'filename': str,
                'file_type': str,
                'num_pages': int
            }
        }
        """
```

**Implementation steps**:

1. **PDF Processing** (`_process_pdf` method):
   - Open PDF with PyPDF2.PdfReader
   - Loop through pages and extract text
   - Extract metadata (title, author, page count)
   - Return structured data

2. **DOCX Processing** (`_process_docx` method):
   - Open DOCX with python-docx
   - Extract paragraphs and tables
   - Get document properties
   - Return structured data

3. **Text Cleaning** (`_clean_text` method):
   - Remove extra whitespaces
   - Normalize newlines
   - Remove special characters
   - Keep punctuation for context

**Example code**:
```python
def _process_pdf(self, file_path: str) -> Dict:
    """Extract text from PDF files."""
    text = ""
    with open(file_path, 'rb') as file:
        reader = PyPDF2.PdfReader(file)
        for page_num, page in enumerate(reader.pages):
            text += f"\n[Page {page_num + 1}]\n{page.extract_text()}"
    
    return {
        'text': self._clean_text(text),
        'metadata': {'num_pages': len(reader.pages)}
    }
```

---

### 1.3 Step 2: Text Chunking

**File**: `backend/services/chunking.py`

**Purpose**: Split documents into smaller, overlapping chunks

**Why chunking?**
- LLMs have token limits (2K-8K tokens)
- Smaller chunks = more precise retrieval
- Overlap preserves context between chunks

**What to implement**:

```python
from langchain.text_splitter import RecursiveCharacterTextSplitter

class TextChunker:
    def __init__(self, chunk_size=1000, chunk_overlap=200):
        """
        chunk_size: Characters per chunk (~250 words)
        chunk_overlap: Characters to overlap (20% of chunk_size)
        """
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
```

**Implementation steps**:

1. **Basic Chunking** (`chunk_text` method):
   - Use RecursiveCharacterTextSplitter
   - Split at paragraph breaks first, then sentences, then words
   - Add metadata to each chunk (index, source, page)
   - Return list of chunk dictionaries

2. **Metadata Preservation**:
   - Each chunk should know its source document
   - Include page number if available
   - Add chunk index for ordering
   - Store total chunks for reference

**Key settings**:
- **chunk_size**: 500-1500 characters (test what works best)
- **chunk_overlap**: 10-20% of chunk_size
- **separators**: Prioritize natural boundaries

---

### 1.4 Step 3: Embedding Generation

**File**: `backend/services/embeddings.py`

**Purpose**: Convert text into numerical vectors (embeddings)

**Why embeddings?**
- Enable semantic search (meaning, not just keywords)
- Capture context and relationships
- Allow efficient similarity calculations

**What to implement**:

```python
from sentence_transformers import SentenceTransformer

class EmbeddingService:
    def __init__(self, model_name="all-MiniLM-L6-v2"):
        """
        Initialize embedding model.
        
        Model options:
        - all-MiniLM-L6-v2: Fast, 384 dim, good quality
        - all-mpnet-base-v2: Best quality, 768 dim
        - multi-qa-MiniLM: Optimized for Q&A
        """
        self.model = SentenceTransformer(model_name)
```

**Implementation steps**:

1. **Single Text Embedding** (`embed_text` method):
   - Take text as input
   - Normalize text (strip, lowercase optional)
   - Generate embedding using model.encode()
   - Normalize embeddings for cosine similarity
   - Return as list of floats

2. **Batch Embedding** (`embed_batch` method):
   - Take list of texts
   - Process in batches (32-64 texts at a time)
   - More efficient than one-by-one
   - Show progress bar
   - Return list of embedding vectors

3. **Caching** (Optional but recommended):
   - Hash text to create cache key
   - Store embeddings in dictionary
   - Check cache before generating
   - Saves computation time

**Example**:
```python
async def embed_text(self, text: str) -> List[float]:
    """Generate embedding for single text."""
    embedding = self.model.encode(
        text,
        convert_to_numpy=True,
        normalize_embeddings=True
    )
    return embedding.tolist()
```

---

### 1.5 Step 4: Vector Store

**File**: `backend/services/vector_store.py`

**Purpose**: Store embeddings and enable fast similarity search

**Vector Store Options**:
- **ChromaDB** (recommended for start): Easy setup, persistent
- **FAISS**: Fastest, good for production
- **Pinecone**: Cloud-based, scalable

**What to implement (using ChromaDB)**:

```python
import chromadb
from chromadb.config import Settings

class VectorStore:
    def __init__(self, collection_name="eduquill_kb"):
        """Initialize ChromaDB."""
        self.client = chromadb.Client(Settings(
            persist_directory="./data/vector_store"
        ))
        self.collection = self.client.get_or_create_collection(
            name=collection_name
        )
```

**Implementation steps**:

1. **Adding Documents** (`add_documents` method):
   - Take texts, embeddings, metadata, and IDs
   - Validate all lists have same length
   - Add to collection
   - Persist to disk
   - Return success message

2. **Similarity Search** (`similarity_search` method):
   - Take query embedding and k (number of results)
   - Optional: metadata filter (e.g., specific document)
   - Query collection
   - Return top k similar chunks
   - Include distance/similarity scores

3. **Document Management**:
   - Delete documents by ID
   - List all documents
   - Get document count
   - Clear collection

**Example**:
```python
async def add_documents(
    self, texts, embeddings, metadatas, ids
):
    """Add documents to vector store."""
    self.collection.add(
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas,
        ids=ids
    )
    self.client.persist()
```

---

### 1.6 Step 5: Retrieval Service

**File**: `backend/services/retrieval.py`

**Purpose**: Combine embeddings and vector store for intelligent retrieval

**What to implement**:

```python
class RetrievalService:
    def __init__(self, embedding_service, vector_store):
        self.embedding_service = embedding_service
        self.vector_store = vector_store
```

**Implementation steps**:

1. **Basic Retrieval** (`retrieve` method):
   - Take user query as input
   - Generate query embedding
   - Search vector store
   - Post-process results
   - Return relevant documents

2. **Post-Processing** (`_post_process_results`):
   - Calculate relevance scores (0-1 scale)
   - Remove duplicate chunks
   - Add source information
   - Format for display
   - Sort by relevance

3. **Advanced: Reranking** (Optional):
   - Retrieve more documents initially (20+)
   - Use cross-encoder to rerank
   - Return top k after reranking
   - Improves quality significantly

4. **Context Optimization** (`optimize_context`):
   - Fit retrieved chunks into token limit
   - Count tokens with tiktoken
   - Include as many chunks as possible
   - Add source attribution

**Complete retrieval flow**:
```python
async def retrieve(self, query: str, k=5):
    # 1. Embed query
    query_embedding = await self.embedding_service.embed_text(query)
    
    # 2. Search vector store
    results = await self.vector_store.similarity_search(
        query_embedding, k=k
    )
    
    # 3. Post-process
    processed = self._post_process_results(results)
    
    return processed
```

---

### 1.7 Complete RAG Pipeline Integration

**File**: `backend/api/routes/documents.py`

**Purpose**: Create endpoint that runs entire pipeline

**What to implement**:

```python
@router.post("/upload")
async def upload_document(file: UploadFile):
    """
    Complete pipeline:
    1. Save file
    2. Process (extract text)
    3. Chunk text
    4. Generate embeddings
    5. Store in vector DB
    """
    # Initialize services
    doc_processor = DocumentProcessor()
    chunker = TextChunker()
    embedding_service = EmbeddingService()
    vector_store = VectorStore()
    
    # Run pipeline
    # ... implementation
    
    return {"message": "Success", "chunks": len(chunks)}
```

**Testing the pipeline**:
1. Upload a test PDF
2. Check vector store has documents
3. Try a search query
4. Verify relevant chunks are returned

---

## 2. LLM Integration

**File**: `backend/core/llm_manager.py`

**Purpose**: Abstract LLM interactions across providers

### 2.1 What to Implement

```python
class LLMManager:
    def __init__(self, provider="ollama", model_name="llama3.1"):
        """
        Initialize LLM based on provider.
        
        Providers:
        - ollama: Local (free, private)
        - groq: Cloud (fast, requires API key)
        - openai: Cloud (best quality, costs money)
        """
        self.provider = provider
        self.model_name = model_name
        
        # Initialize client based on provider
        if provider == "ollama":
            import ollama
            self.client = ollama
        elif provider == "groq":
            from groq import Groq
            self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        # ... etc
```

### 2.2 Generation Method

**What to implement**:

1. **Basic Generation** (`generate` method):
   - Build messages list (system, user, context)
   - Call provider-specific method
   - Handle errors gracefully
   - Return generated text

2. **Provider-Specific Methods**:
   - `_generate_ollama()`: Use ollama.chat()
   - `_generate_groq()`: Use groq API
   - `_generate_openai()`: Use OpenAI API

3. **Streaming** (`generate_stream` method):
   - Return async iterator
   - Yield chunks as they arrive
   - Enable real-time responses

**Example**:
```python
async def generate(self, prompt, system_message=None, context=None):
    """Generate completion."""
    messages = []
    
    if system_message:
        messages.append({"role": "system", "content": system_message})
    
    if context:
        messages.append({"role": "system", "content": f"Context:\n{context}"})
    
    messages.append({"role": "user", "content": prompt})
    
    # Route to provider
    if self.provider == "ollama":
        return await self._generate_ollama(messages)
    # ... etc
```

---

## 3. Conversation Memory

**File**: `backend/core/memory.py`

**Purpose**: Remember conversation history for context

### 3.1 What to Implement

```python
class ConversationMemory:
    def __init__(self, session_id, max_turns=10):
        """
        Initialize memory for a session.
        
        max_turns: How many turns to remember
        """
        self.session_id = session_id
        self.messages = []  # Store messages
        self.max_turns = max_turns
```

### 3.2 Methods to Implement

1. **Add Message** (`add_message`):
   - Add user or assistant message
   - Include timestamp
   - Store metadata (sources, etc.)
   - Trim old messages if exceeds max_turns

2. **Get History** (`get_history`):
   - Return recent messages
   - Format for display
   - Optional: filter by role

3. **Get Context for LLM** (`get_context_for_llm`):
   - Format messages for LLM
   - Fit within token limit
   - Include only relevant turns
   - Most recent messages first

4. **Clear** (`clear`):
   - Reset conversation
   - Start fresh session

**Example**:
```python
def add_message(self, role, content, metadata=None):
    """Add message to history."""
    self.messages.append({
        'role': role,
        'content': content,
        'timestamp': datetime.utcnow(),
        'metadata': metadata or {}
    })
    
    # Keep only max_turns
    if len(self.messages) > self.max_turns * 2:
        self.messages = self.messages[-(self.max_turns * 2):]
```

---

## 4. RAG Agent

**File**: `backend/agents/rag_agent.py`

**Purpose**: Combine everything into intelligent Q&A agent

### 4.1 What to Implement

```python
from backend.agents.base_agent import BaseAgent

class RAGAgent(BaseAgent):
    def __init__(self, llm_manager, retrieval_service):
        super().__init__("RAG Agent", llm_manager)
        self.retrieval = retrieval_service
        self.memories = {}  # Store session memories
```

### 4.2 Main Run Method

**What to implement**:

```python
async def run(self, input_data: dict) -> dict:
    """
    Process query with RAG.
    
    Input: {
        'query': str,
        'session_id': str,
        'include_sources': bool
    }
    
    Output: {
        'response': str,
        'sources': list,
        'session_id': str
    }
    """
    # 1. Get/create memory
    memory = self._get_or_create_memory(input_data['session_id'])
    
    # 2. Retrieve relevant docs
    docs = await self.retrieval.retrieve(input_data['query'], k=5)
    
    # 3. Format context
    context = self._format_context(docs)
    
    # 4. Get conversation history
    history = memory.get_context_for_llm()
    
    # 5. Build prompt
    prompt = self._build_prompt(input_data['query'], context, history)
    
    # 6. Generate response
    response = await self.llm_manager.generate(prompt, system_message=RAG_SYSTEM_PROMPT)
    
    # 7. Update memory
    memory.add_message('user', input_data['query'])
    memory.add_message('assistant', response)
    
    # 8. Format sources
    sources = self._format_sources(docs)
    
    return {
        'response': response,
        'sources': sources,
        'session_id': input_data['session_id']
    }
```

### 4.3 Helper Methods

**What to implement**:

1. **Format Context** (`_format_context`):
   - Take retrieved documents
   - Format as readable context
   - Include source attribution
   - Keep within token limit

2. **Build Prompt** (`_build_prompt`):
   - Combine context, history, and query
   - Structure clearly for LLM
   - Include instructions

3. **Format Sources** (`_format_sources`):
   - Extract source information
   - Format for frontend display
   - Include relevance scores

**Example**:
```python
def _format_context(self, docs):
    """Format retrieved docs as context."""
    parts = []
    for i, doc in enumerate(docs, 1):
        parts.append(f"[Source {i}] {doc['source']}:\n{doc['text']}")
    return "\n\n".join(parts)
```

---

## 5. Quiz Generation System

**File**: `backend/agents/quiz_agent.py`

**Purpose**: Generate quizzes from course materials

### 5.1 What to Implement

```python
class QuizGeneratorAgent(BaseAgent):
    def __init__(self, llm_manager, retrieval_service):
        super().__init__("Quiz Generator", llm_manager)
        self.retrieval = retrieval_service
```

### 5.2 Quiz Generation Flow

**Steps to implement**:

1. **Retrieve Content**:
   - If topic provided: retrieve relevant chunks
   - If document IDs provided: get those documents
   - Extract key concepts

2. **Generate Questions**:
   - Build prompt with content and requirements
   - Specify question type (MCQ, True/False, Short Answer)
   - Set difficulty level
   - Request specific number of questions

3. **Parse Response**:
   - Extract questions from LLM response
   - Parse options for MCQ
   - Extract correct answers
   - Generate explanations

4. **Validate Questions**:
   - Check format is correct
   - Ensure answers provided
   - Verify difficulty appropriate
   - Remove duplicates

**Example prompt structure**:
```python
def _build_quiz_prompt(self, content, config):
    """Build prompt for quiz generation."""
    prompt = f"""Generate {config['num_questions']} quiz questions based on this content:

Content:
{content}

Requirements:
- Question types: {config['question_types']}
- Difficulty: {config['difficulty']}
- Include correct answer and explanation

Format each question as:
Q: [Question]
A) [Option 1]
B) [Option 2]
C) [Option 3]
D) [Option 4]
Correct: [Letter]
Explanation: [Why this is correct]
"""
    return prompt
```

---

## 6. Assessment System

**File**: `backend/agents/assessment_agent.py`

**Purpose**: Grade quizzes and provide feedback

### 6.1 What to Implement

```python
class AssessmentAgent(BaseAgent):
    def __init__(self, llm_manager):
        super().__init__("Assessment Agent", llm_manager)
```

### 6.2 Assessment Flow

**Steps to implement**:

1. **Grade MCQ/True-False** (Rule-based):
   - Compare user answer with correct answer
   - Calculate score (correct/total)
   - Mark each question

2. **Grade Short Answer** (AI-powered):
   - Use LLM to evaluate answer
   - Compare with expected answer
   - Consider partial credit
   - Generate feedback

3. **Generate Feedback**:
   - For each question, explain correctness
   - Identify misconceptions
   - Suggest improvements
   - Provide learning resources

4. **Identify Knowledge Gaps**:
   - Analyze wrong answers
   - Find patterns
   - Categorize by topic
   - Prioritize by importance

**Example**:
```python
async def grade_short_answer(self, question, user_answer, correct_answer):
    """Grade short answer question."""
    prompt = f"""Evaluate this student answer:

Question: {question}
Expected Answer: {correct_answer}
Student Answer: {user_answer}

Provide:
1. Score (0-100)
2. Feedback
3. What was correct/incorrect

Format:
Score: [number]
Feedback: [detailed feedback]
"""
    
    result = await self.llm_manager.generate(prompt)
    return self._parse_grading_result(result)
```

---

## 7. Study Plan Generator

**File**: `backend/agents/study_plan_agent.py`

**Purpose**: Create personalized study schedules

### 7.1 What to Implement

```python
class StudyPlanAgent(BaseAgent):
    def __init__(self, llm_manager):
        super().__init__("Study Plan Agent", llm_manager)
```

### 7.2 Study Plan Generation

**Steps to implement**:

1. **Analyze Requirements**:
   - Learning goals
   - Timeline (start/end dates)
   - Daily available hours
   - Topics to cover
   - Current knowledge level

2. **Generate Schedule**:
   - Break goals into milestones
   - Distribute topics over timeline
   - Create daily/weekly sessions
   - Include review sessions
   - Apply spaced repetition

3. **Optimize Schedule**:
   - Respect user's availability
   - Balance topic difficulty
   - Include breaks
   - Add buffer time

4. **Format Output**:
   - Weekly breakdown
   - Daily tasks
   - Milestones with dates
   - Progress tracking points

**Example**:
```python
async def generate_plan(self, config):
    """Generate study plan."""
    prompt = f"""Create a study plan:

Goals: {config['goals']}
Timeline: {config['start_date']} to {config['target_date']}
Daily study hours: {config['daily_hours']}
Topics: {config['topics']}

Create a detailed week-by-week study plan with:
- Daily sessions
- Specific topics per session
- Milestones
- Review sessions
"""
    
    plan = await self.llm_manager.generate(prompt)
    return self._parse_study_plan(plan)
```

---

## 8. Recommendation System

**File**: `backend/agents/recommendation_agent.py`

**Purpose**: Recommend learning resources

### 8.1 What to Implement

```python
class RecommendationAgent(BaseAgent):
    def __init__(self, llm_manager, course_api_manager):
        super().__init__("Recommendation Agent", llm_manager)
        self.course_api = course_api_manager
```

### 8.2 Recommendation Flow

**Steps to implement**:

1. **Analyze User Profile**:
   - Learning history
   - Quiz performance
   - Topics of interest
   - Skill gaps

2. **Generate Recommendations**:
   - **Courses**: Search external APIs (Coursera, Udemy)
   - **Materials**: Find relevant articles/videos
   - **Certifications**: Match to career goals
   - **Documents**: Relevant from knowledge base

3. **Rank Recommendations**:
   - Relevance to user goals
   - Difficulty level match
   - User ratings
   - Completion rate

4. **Format Output**:
   - Title, description
   - Provider/source
   - Duration, cost
   - Rating
   - Why recommended

---

## 9. Voice Assistant

**File**: `backend/agents/voice_agent.py`

**Purpose**: Handle voice interactions

### 9.1 What to Implement

```python
class VoiceAgent(BaseAgent):
    def __init__(self, llm_manager, rag_agent):
        super().__init__("Voice Agent", llm_manager)
        self.rag_agent = rag_agent
```

### 9.2 Voice Processing

**Steps to implement**:

1. **Speech-to-Text** (`speech_to_text` method):
   - Receive audio data
   - Use Whisper or cloud STT service
   - Return transcribed text
   - Handle different languages

2. **Process Query** (use RAG agent):
   - Send transcribed text to RAG agent
   - Get response
   - Return text response

3. **Text-to-Speech** (`text_to_speech` method):
   - Take response text
   - Use TTS service (ElevenLabs, Google)
   - Return audio data
   - Match input language

**Example**:
```python
async def process_voice_query(self, audio_data, language="en"):
    """Process voice query end-to-end."""
    # 1. Transcribe
    text = await self.speech_to_text(audio_data, language)
    
    # 2. Get response from RAG
    response = await self.rag_agent.run({'query': text})
    
    # 3. Convert to speech
    audio_response = await self.text_to_speech(
        response['response'], 
        language
    )
    
    return {
        'text_query': text,
        'text_response': response['response'],
        'audio_response': audio_response
    }
```

---

## 10. Translation System

**File**: `backend/agents/translation_agent.py`

**Purpose**: Multilingual support

### 10.1 What to Implement

```python
class TranslationAgent(BaseAgent):
    def __init__(self, llm_manager):
        super().__init__("Translation Agent", llm_manager)
```

### 10.2 Translation Methods

**Steps to implement**:

1. **Detect Language** (`detect_language`):
   - Take text input
   - Use language detection library
   - Return language code

2. **Translate Text** (`translate`):
   - Use translation API (Google, DeepL)
   - Or use LLM for translation
   - Preserve formatting
   - Handle technical terms

3. **Translate Conversation**:
   - Translate entire chat history
   - Maintain context
   - Keep speaker attribution

---

## 11. API Integration

**File**: `backend/api/routes/chat.py` (example)

**Purpose**: Create REST API endpoints

### 11.1 What to Implement

```python
from fastapi import APIRouter, HTTPException
from backend.schemas.chat import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("/message", response_model=ChatResponse)
async def send_message(request: ChatRequest):
    """
    Send message to chatbot.
    
    Steps:
    1. Validate request
    2. Call RAG agent
    3. Format response
    4. Handle errors
    """
    try:
        # Initialize agent
        rag_agent = get_rag_agent()
        
        # Process query
        result = await rag_agent.run({
            'query': request.message,
            'session_id': request.session_id,
            'include_sources': request.include_sources
        })
        
        # Return response
        return ChatResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

### 11.2 All Endpoints to Implement

**Auth Routes** (`backend/api/routes/auth.py`):
- POST `/auth/register` - Register user
- POST `/auth/login` - Login (get JWT token)
- POST `/auth/logout` - Logout
- GET `/auth/me` - Get current user

**Chat Routes** (`backend/api/routes/chat.py`):
- POST `/chat/message` - Send message
- GET `/chat/history/{session_id}` - Get history
- DELETE `/chat/history/{session_id}` - Clear history

**Quiz Routes** (`backend/api/routes/quiz.py`):
- POST `/quiz/generate` - Generate quiz
- GET `/quiz/{quiz_id}` - Get quiz
- POST `/quiz/{quiz_id}/submit` - Submit answers
- GET `/quiz/{quiz_id}/results` - Get results

**Document Routes** (`backend/api/routes/documents.py`):
- POST `/documents/upload` - Upload document
- GET `/documents` - List documents
- DELETE `/documents/{doc_id}` - Delete document

---

## 12. Frontend Implementation

**File**: `frontend/pages/1_chat.py` (example)

**Purpose**: Build user interface with Streamlit

### 12.1 Chat Page Example

**What to implement**:

```python
import streamlit as st
from frontend.utils.api_client import APIClient

st.title("💬 AI Chat Assistant")

# Initialize session state
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

# Display chat history
for message in st.session_state.chat_history:
    with st.chat_message(message['role']):
        st.write(message['content'])
        if message.get('sources'):
            with st.expander("📚 Sources"):
                for source in message['sources']:
                    st.write(f"- {source['document_name']}")

# Chat input
if user_input := st.chat_input("Ask a question..."):
    # Display user message
    st.chat_message("user").write(user_input)
    
    # Call API
    client = APIClient()
    response = client.send_message(user_input)
    
    # Display assistant response
    with st.chat_message("assistant"):
        st.write(response['message'])
        if response['sources']:
            with st.expander("📚 Sources"):
                for source in response['sources']:
                    st.write(f"- {source['document_name']}")
    
    # Update history
    st.session_state.chat_history.append({
        'role': 'user',
        'content': user_input
    })
    st.session_state.chat_history.append({
        'role': 'assistant',
        'content': response['message'],
        'sources': response['sources']
    })
```

### 12.2 API Client

**File**: `frontend/utils/api_client.py`

**What to implement**:

```python
import requests

class APIClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
    
    def send_message(self, message, session_id=None):
        """Send message to chat API."""
        response = requests.post(
            f"{self.base_url}/chat/message",
            json={
                'message': message,
                'session_id': session_id,
                'include_sources': True
            }
        )
        return response.json()
    
    def upload_document(self, file):
        """Upload document."""
        files = {'file': file}
        response = requests.post(
            f"{self.base_url}/documents/upload",
            files=files
        )
        return response.json()
```

---

## Implementation Priority

### Week 1: RAG Pipeline Foundation
1. ✅ Document processor
2. ✅ Text chunker
3. ✅ Embedding service
4. ✅ Vector store
5. ✅ Retrieval service
6. ✅ Test with sample documents

### Week 2: LLM & RAG Agent
1. ✅ LLM manager (one provider first)
2. ✅ Conversation memory
3. ✅ RAG agent
4. ✅ Prompt templates
5. ✅ Chat API endpoint
6. ✅ Test chatbot

### Week 3: Quiz System
1. ✅ Quiz generator agent
2. ✅ Assessment agent
3. ✅ Quiz API endpoints
4. ✅ Frontend quiz pages
5. ✅ Test quiz generation

### Week 4: Advanced Features
1. ✅ Study plan agent
2. ✅ Recommendation agent
3. ✅ API endpoints
4. ✅ Frontend pages
5. ✅ Integration testing

### Week 5: Voice & Translation
1. ✅ Voice agent
2. ✅ Translation agent
3. ✅ API endpoints
4. ✅ Frontend pages
5. ✅ Full testing

### Week 6: Polish & Deploy
1. ✅ Bug fixes
2. ✅ UI improvements
3. ✅ Documentation
4. ✅ Deployment
5. ✅ Final testing

---

## Testing Strategy

### Unit Tests
Test each component independently:
```python
# test_document_processor.py
def test_pdf_processing():
    processor = DocumentProcessor()
    result = processor.process_document("test.pdf")
    assert 'text' in result
    assert len(result['text']) > 0

# test_chunking.py
def test_text_chunking():
    chunker = TextChunker(chunk_size=100)
    chunks = chunker.chunk_text("Long text here...")
    assert len(chunks) > 0
    assert all(len(c['text']) <= 100 for c in chunks)
```

### Integration Tests
Test components working together:
```python
# test_rag_pipeline.py
async def test_full_pipeline():
    # Upload document
    doc_id = await upload_test_document()
    
    # Query
    result = await rag_agent.run({'query': 'test question'})
    
    # Verify
    assert 'response' in result
    assert len(result['sources']) > 0
```

### API Tests
Test endpoints:
```python
# test_api.py
def test_chat_endpoint():
    response = client.post("/chat/message", json={
        'message': 'Hello',
        'session_id': 'test'
    })
    assert response.status_code == 200
    assert 'response' in response.json()
```

---

## Common Issues & Solutions

### Issue: Embeddings too slow
**Solution**: Use batch processing, smaller model, or GPU

### Issue: Vector search not accurate
**Solution**: Adjust chunk size, try different embedding model, add reranking

### Issue: LLM responses off-topic
**Solution**: Improve prompts, increase retrieval k, add conversation context

### Issue: Out of memory
**Solution**: Reduce batch size, use smaller chunks, optimize caching

### Issue: API timeout
**Solution**: Add async processing, implement streaming, optimize queries

---

## Success Criteria

Your implementation is successful when:

✅ **RAG Pipeline**:
- Documents upload and process correctly
- Chunks stored in vector database
- Queries return relevant documents
- Chatbot answers using context

✅ **Quiz System**:
- Generates diverse questions
- Grades accurately
- Provides helpful feedback
- Tracks performance

✅ **Study Plans**:
- Creates realistic schedules
- Adapts to user input
- Tracks progress
- Sends reminders

✅ **Complete System**:
- All features work together
- UI is intuitive
- Response times acceptable
- Error handling robust

---

## Next Steps

1. **Start with RAG pipeline** - This is the foundation
2. **Test each component** as you build it
3. **Integrate incrementally** - Don't try to build everything at once
4. **Get feedback early** - Test with real users
5. **Iterate and improve** - Refine based on testing

**You have complete guidance in every file's TODO comments. Follow them step by step!**

Good luck with implementation! 🚀
