# EduQuill - Project Structure Overview

This document provides a complete overview of the EduQuill project structure, explaining the purpose of each directory and file.

## 📁 Root Directory Structure

```
EduQuill/
├── backend/                    # FastAPI Backend Application
├── frontend/                   # Streamlit Frontend Application
├── data/                      # Data storage (gitignored)
├── logs/                      # Application logs (gitignored)
├── docs/                      # Documentation files
├── .env.example               # Environment variables template
├── .gitignore                 # Git ignore rules
└── README.md                  # Main project documentation
```

## 🔧 Backend Directory

```
backend/
├── main.py                    # FastAPI application entry point
├── __init__.py               # Package initialization
├── requirements.txt          # Python dependencies
│
├── api/                      # API Layer
│   ├── __init__.py
│   └── routes/              # API Route Modules
│       ├── __init__.py
│       ├── auth.py          # Authentication endpoints
│       ├── chat.py          # Chat/RAG endpoints
│       ├── quiz.py          # Quiz generation endpoints
│       ├── assessment.py    # Assessment endpoints
│       ├── study_plan.py    # Study plan endpoints
│       ├── recommendations.py # Recommendation endpoints
│       ├── voice.py         # Voice assistant endpoints
│       ├── documents.py     # Document management endpoints
│       └── translation.py   # Translation endpoints
│
├── agents/                   # AI Agent Implementations
│   ├── __init__.py
│   ├── base_agent.py        # Base agent class
│   ├── rag_agent.py         # RAG chatbot agent
│   ├── quiz_agent.py        # Quiz generation agent
│   ├── assessment_agent.py  # Assessment agent
│   ├── study_plan_agent.py  # Study plan agent
│   ├── recommendation_agent.py # Recommendation agent
│   ├── voice_agent.py       # Voice assistant agent
│   └── translation_agent.py # Translation agent
│
├── services/                 # Business Logic Services
│   ├── __init__.py
│   ├── document_processor.py # Document processing
│   ├── chunking.py          # Text chunking
│   ├── embeddings.py        # Embedding generation
│   ├── vector_store.py      # Vector database management
│   ├── retrieval.py         # Document retrieval
│   └── external_apis.py     # External API integrations
│
├── core/                     # Core Utilities
│   ├── __init__.py
│   ├── config.py            # Configuration management
│   ├── llm_manager.py       # LLM integration
│   ├── memory.py            # Conversation memory
│   ├── prompts.py           # Prompt templates
│   └── auth.py              # Authentication utilities
│
└── schemas/                  # Pydantic Data Models
    ├── __init__.py
    ├── user.py              # User schemas
    ├── chat.py              # Chat schemas
    ├── quiz.py              # Quiz schemas
    ├── assessment.py        # Assessment schemas
    ├── study_plan.py        # Study plan schemas
    ├── recommendations.py   # Recommendation schemas
    ├── voice.py             # Voice schemas
    ├── document.py          # Document schemas
    └── translation.py       # Translation schemas
```

### Backend File Purposes

#### main.py
- FastAPI application initialization
- Middleware configuration
- Router inclusion
- Startup/shutdown events

#### api/routes/
Each route file handles specific API endpoints:
- **auth.py**: User registration, login, token management
- **chat.py**: Conversational AI interactions
- **quiz.py**: Quiz generation and retrieval
- **assessment.py**: Quiz grading and feedback
- **study_plan.py**: Study plan creation and management
- **recommendations.py**: Learning resource recommendations
- **voice.py**: Voice input/output processing
- **documents.py**: Document upload and management
- **translation.py**: Text translation services

#### agents/
AI agent implementations following agentic architecture:
- **base_agent.py**: Common agent interface and functionality
- **rag_agent.py**: RAG-based conversational responses
- **quiz_agent.py**: AI-powered quiz generation
- **assessment_agent.py**: Automated assessment and grading
- **study_plan_agent.py**: Personalized study planning
- **recommendation_agent.py**: Learning resource recommendations
- **voice_agent.py**: Voice interaction processing
- **translation_agent.py**: Multilingual support

#### services/
Business logic implementations:
- **document_processor.py**: Extract text from various formats
- **chunking.py**: Split text into semantic chunks
- **embeddings.py**: Generate text embeddings
- **vector_store.py**: Manage vector database operations
- **retrieval.py**: Retrieve relevant documents
- **external_apis.py**: Integrate with external services

#### core/
Core system components:
- **config.py**: Environment and configuration management
- **llm_manager.py**: LLM provider abstraction
- **memory.py**: Conversation context management
- **prompts.py**: Prompt template definitions
- **auth.py**: JWT authentication and authorization

#### schemas/
Pydantic models for data validation and serialization

## 🎨 Frontend Directory

```
frontend/
├── app.py                    # Main Streamlit application
├── __init__.py              # Package initialization
├── requirements.txt         # Python dependencies
│
├── pages/                   # Application Pages
│   ├── 0_login.py          # Login page
│   ├── 1_chat.py           # Chat interface
│   ├── 2_quiz_generator.py # Quiz generation interface
│   ├── 3_assessment.py     # Assessment results
│   ├── 4_study_plan.py     # Study plan management
│   ├── 5_recommendations.py # Recommendations display
│   ├── 6_voice_assistant.py # Voice interaction
│   ├── 7_documents.py      # Document management
│   └── 8_settings.py       # User settings
│
├── components/              # Reusable UI Components
│   ├── __init__.py
│   ├── chat_message.py     # Chat message component
│   ├── quiz_question.py    # Quiz question component
│   └── progress_bar.py     # Progress bar component
│
└── utils/                   # Utility Functions
    ├── __init__.py
    ├── api_client.py       # API communication client
    ├── auth.py             # Authentication utilities
    ├── session_state.py    # Session state management
    └── formatting.py       # Display formatting utilities
```

### Frontend File Purposes

#### app.py
- Main application entry point
- Navigation configuration
- Session state initialization
- Authentication check

#### pages/
Each page represents a feature:
- **0_login.py**: User authentication
- **1_chat.py**: Main RAG chatbot interface
- **2_quiz_generator.py**: Quiz creation interface
- **3_assessment.py**: View quiz results and feedback
- **4_study_plan.py**: Study plan creation and tracking
- **5_recommendations.py**: Browse learning recommendations
- **6_voice_assistant.py**: Voice interaction interface
- **7_documents.py**: Upload and manage documents
- **8_settings.py**: User preferences and settings

#### components/
Reusable UI components for consistent interface

#### utils/
Helper functions for common operations

## 📊 Data Directory

```
data/
├── uploads/                 # Uploaded documents
├── vector_store/           # Vector database files
└── models/                 # Downloaded model files
```

**Note:** This directory is gitignored. Contents are generated during runtime.

## 📝 Documentation Directory

```
docs/
├── DEVELOPMENT_GUIDE.md    # Development instructions
├── API_DOCUMENTATION.md    # API reference (to be created)
├── DEPLOYMENT_GUIDE.md     # Deployment instructions (to be created)
└── USER_GUIDE.md           # User manual (to be created)
```

## 🔑 Configuration Files

### .env.example
Template for environment variables including:
- Application settings
- LLM configuration (Ollama/Groq/OpenAI)
- Vector store settings
- API keys for external services
- Authentication secrets
- Database connections

### .gitignore
Specifies files to exclude from version control:
- Environment files (.env)
- Python cache (__pycache__)
- Data directories
- Log files
- IDE settings

## 📦 Dependencies

### backend/requirements.txt
Python packages for backend:
- FastAPI, Uvicorn (web framework)
- LangChain (LLM framework)
- Sentence-Transformers (embeddings)
- ChromaDB/FAISS (vector store)
- PyPDF2, python-docx (document processing)
- Authentication libraries
- LLM provider SDKs

### frontend/requirements.txt
Python packages for frontend:
- Streamlit (UI framework)
- Requests/HTTPX (API client)
- Pandas (data handling)
- Plotly (visualizations)

## 🔄 Data Flow

```
User → Frontend (Streamlit) → API (FastAPI) → Agent → Service → LLM/Vector Store
                                                ↓
                                            Response
                                                ↓
User ← Frontend ← API ← Agent ← Service ← LLM/Vector Store
```

## 🎯 Key Design Principles

1. **Separation of Concerns**: Clear boundaries between layers
2. **Modularity**: Independent, reusable components
3. **Scalability**: Easy to add new features
4. **Maintainability**: Well-organized, documented code
5. **Flexibility**: Support multiple LLM and vector store providers

## 🚀 Getting Started

1. Start with `.env.example` - configure your environment
2. Install dependencies from requirements.txt files
3. Implement RAG pipeline in services/
4. Create agents using base_agent.py
5. Add API endpoints in api/routes/
6. Build frontend pages
7. Test and iterate

## 📚 Additional Resources

- [Development Guide](DEVELOPMENT_GUIDE.md)
- [README.md](../README.md) - Main project documentation
- API Documentation: http://localhost:8000/docs (when backend running)

---

This structure supports the complete EduQuill AI learning platform with:
- ✅ RAG-powered chatbot
- ✅ AI quiz generation
- ✅ Automated assessment
- ✅ Study plan generation
- ✅ Learning recommendations
- ✅ Voice interaction
- ✅ Multilingual support
- ✅ Document management

All organized following best practices for FastAPI and Streamlit applications.
