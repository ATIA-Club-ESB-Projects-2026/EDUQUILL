# EduQuill 📚

![EduQuill Banner](https://img.shields.io/badge/EduQuill-AI%20Powered%20Education-blue?style=for-the-badge)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![React](https://img.shields.io/badge/react-18.0+-61dafb.svg)](https://reactjs.org/)

> **Empowering Education Through AI** - An intelligent, accessible, and open-source educational platform that transforms teaching and learning through RAG-powered tutoring, automated assessment, and inclusive design.

---

## 🌟 Overview

EduQuill is a comprehensive AI-powered educational platform designed to streamline tutoring, quiz generation, and assessment for modern classrooms. Built entirely with open-source technologies, it provides:

- 🤖 **Intelligent RAG-Powered Tutor Chatbot** with multilingual support
- 📝 **Automated Quiz Generation** from syllabus materials
- ✅ **AI-Powered Auto-Grading** with structured feedback
- 📊 **Comprehensive Analytics Dashboard** for tracking progress
- ♿ **Full Accessibility Features** including TTS/STT
- 🌍 **Multilingual Support** (English, French, Arabic, and more)
- 📅 **Personalized Study Planner** with adaptive scheduling

---

## 📋 Table of Contents

- [Features](#-features)
- [System Architecture](#-system-architecture)
- [Tech Stack](#-tech-stack)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Configuration](#configuration)
- [Usage](#-usage)
- [API Documentation](#-api-documentation)
- [Development](#-development)
- [Testing](#-testing)
- [Deployment](#-deployment)
- [Contributing](#-contributing)
- [Team](#-team)
- [License](#-license)
- [Acknowledgments](#-acknowledgments)

---

## ✨ Features

### 🎓 AI Tutor Chatbot
- **RAG-Powered Q&A**: Context-aware answers grounded in course materials
- **Conversational Memory**: Multi-turn dialogues with session context
- **Multilingual Support**: Seamless translation between English, French, and Arabic
- **Source Attribution**: Transparent citations from course documents
- **Voice Interaction**: Text-to-speech and speech-to-text capabilities

### 📝 Assessment Tools
- **Automated Quiz Generation**: Create MCQ and short-answer questions from syllabus
- **Teacher Review Interface**: Edit and customize generated questions
- **Flexible Publishing**: Assign quizzes to students with deadlines
- **Multiple Question Types**: MCQ, short answer, and essay formats

### ✅ Auto-Grading & Feedback
- **Instant MCQ Grading**: Automated correction with detailed explanations
- **LLM-Powered Essay Grading**: Intelligent assessment of short answers
- **Structured Feedback**: Constructive comments and improvement suggestions
- **Performance Analytics**: Track individual and class-wide progress

### 📊 Analytics Dashboard
- **Progress Tracking**: Visual representations of student performance
- **Learning Trends**: Identify strengths and areas for improvement
- **Class Analytics**: Aggregate statistics for teachers
- **Export Capabilities**: Download reports and summaries

### ♿ Accessibility Features
- **Screen Reader Compatible**: Full WCAG 2.1 AA compliance
- **Text-to-Speech**: Natural voice synthesis using Whisper
- **Speech-to-Text**: Voice input for questions and answers
- **Keyboard Navigation**: Complete keyboard accessibility
- **High Contrast Mode**: Optimized for visual impairments

### 📅 Study Planner
- **Personalized Schedules**: AI-generated revision plans based on timetables
- **Exam Integration**: Optimize study time around test dates
- **Progress Adaptation**: Dynamic adjustments based on performance
- **Resource Recommendations**: Curated learning materials from open educational APIs

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        React + Vite Frontend                     │
│                     (UI Components & State)                      │
└───────────────────────────┬─────────────────────────────────────┘
                            │ REST API / WebSocket
┌───────────────────────────▼─────────────────────────────────────┐
│                      FastAPI Gateway                             │
│                   (Authentication & Routing)                     │
└─────┬──────────┬──────────┬──────────┬──────────┬──────────────┘
      │          │          │          │          │
┌─────▼────┐ ┌──▼─────┐ ┌──▼────┐ ┌───▼────┐ ┌──▼────────┐
│ RAG      │ │ Quiz   │ │ Auto  │ │ Study  │ │ Analytics │
│ Engine   │ │ Gen    │ │ Grader│ │ Planner│ │ Service   │
└─────┬────┘ └────────┘ └───────┘ └────────┘ └───────────┘
      │
┌─────▼────────────────────────────────────────────────────┐
│            LLM Service (Ollama / Groq API)               │
│         (Llama 3, Mistral, Gemma models)                 │
└──────────────────────────────────────────────────────────┘
      │
┌─────▼────────────┬───────────────────┬───────────────────┐
│ Vector DB        │ PostgreSQL        │ Redis Cache       │
│ (ChromaDB/FAISS) │ (Main Database)   │ (Sessions)        │
└──────────────────┴───────────────────┴───────────────────┘
```

---

## 🛠️ Tech Stack

### Backend
| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Framework** | FastAPI | High-performance REST API |
| **RAG Engine** | Haystack / LangChain | Document retrieval and processing |
| **LLM** | Ollama (Llama 3, Mistral, Gemma) | Local inference |
| **LLM API** | Groq API | Fast cloud-based inference |
| **Vector DB** | ChromaDB / FAISS | Embedding storage and similarity search |
| **Translation** | MarianMT / M2M100 / NLLB | Multilingual support |
| **Database** | PostgreSQL | Persistent data storage |
| **Cache** | Redis | Session and query caching |

### Frontend
| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Framework** | React 18 | UI components and state management |
| **Build Tool** | Vite.js | Fast development and bundling |
| **Styling** | Tailwind CSS | Responsive design |
| **Charts** | Chart.js / Recharts | Data visualization |
| **Icons** | Lucide React | UI icons |

### AI & NLP
- **Speech Recognition**: Whisper (OpenAI)
- **Text-to-Speech**: Browser Web Speech API / ElevenLabs
- **Document Processing**: PyPDF2, python-docx
- **NLP Libraries**: spaCy, transformers

### DevOps
- **Containerization**: Docker & Docker Compose
- **CI/CD**: GitHub Actions
- **Monitoring**: Prometheus + Grafana
- **Logging**: ELK Stack

---

## 🚀 Getting Started

### Prerequisites

- **Python**: 3.9 or higher
- **Node.js**: 18.0 or higher
- **Docker**: Latest version (optional but recommended)
- **Git**: For version control
- **Ollama**: For local LLM inference (or Groq API key)

### Installation

#### 1. Clone the Repository

```bash
git clone https://github.com/your-org/eduquill.git
cd eduquill
```

#### 2. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Unix/MacOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install Ollama and pull models
# Visit https://ollama.ai for installation
ollama pull llama3
ollama pull mistral
```

#### 3. Frontend Setup

```bash
# Navigate to frontend directory
cd ../frontend

# Install dependencies
npm install

# or using yarn
yarn install
```

#### 4. Database Setup

```bash
# Start PostgreSQL (using Docker)
docker run --name eduquill-db \
  -e POSTGRES_PASSWORD=your_password \
  -e POSTGRES_DB=eduquill \
  -p 5432:5432 \
  -d postgres:15

# Run migrations
cd ../backend
alembic upgrade head
```

#### 5. Vector Database Setup

```bash
# ChromaDB is embedded - no separate installation needed
# Or for FAISS:
pip install faiss-cpu
```

### Configuration

#### Backend Configuration

Create a `.env` file in the `backend` directory:

```env
# Database
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/eduquill

# LLM Configuration
OLLAMA_BASE_URL=http://localhost:11434
GROQ_API_KEY=your_groq_api_key_here
USE_GROQ_FALLBACK=true

# Vector Database
VECTOR_DB_TYPE=chromadb
VECTOR_DB_PATH=./data/vectordb

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT
SECRET_KEY=your-secret-key-change-this
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Multilingual
DEFAULT_LANGUAGE=en
SUPPORTED_LANGUAGES=en,fr,ar

# API Rate Limiting
RATE_LIMIT_PER_MINUTE=60
```

#### Frontend Configuration

Create a `.env` file in the `frontend` directory:

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000/ws
VITE_ENABLE_ANALYTICS=true
```

### Running the Application

#### Using Docker Compose (Recommended)

```bash
# From project root
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

#### Manual Startup

**Backend:**
```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend:**
```bash
cd frontend
npm run dev
```

**Access the application:**
- Frontend: http://localhost:5173
- API Documentation: http://localhost:8000/docs
- API Redoc: http://localhost:8000/redoc

---

## 📖 Usage

### For Students

1. **Ask Questions**: Use the AI tutor chatbot for instant help
   - Type or speak your question
   - Get context-aware answers with source citations
   - Continue the conversation for deeper understanding

2. **Take Quizzes**: Practice with auto-generated assessments
   - Access assigned quizzes from your dashboard
   - Get instant feedback on MCQ questions
   - Review detailed explanations for incorrect answers

3. **Track Progress**: Monitor your learning journey
   - View performance analytics
   - Identify areas for improvement
   - Follow personalized study plans

4. **Accessibility**: Use features that work for you
   - Enable text-to-speech for audio learning
   - Use voice input for hands-free interaction
   - Adjust contrast and font sizes

### For Teachers

1. **Upload Materials**: Add course documents for RAG
   ```bash
   # Supported formats: PDF, DOCX, TXT
   POST /api/v1/documents/upload
   ```

2. **Generate Quizzes**: Auto-create assessments from syllabus
   - Upload syllabus or paste text
   - Specify question count and types
   - Review and edit generated questions
   - Publish to students

3. **Review Student Work**: Auto-grade submissions
   - MCQ questions graded instantly
   - Short answers assessed by LLM
   - Provide additional feedback if needed

4. **Analyze Performance**: View class analytics
   - Track overall class progress
   - Identify struggling students
   - Export reports for records

---

## 📡 API Documentation

### Authentication

```bash
POST /api/v1/auth/register
POST /api/v1/auth/login
POST /api/v1/auth/refresh
```

### Chat Endpoints

```bash
# Send a question to the AI tutor
POST /api/v1/chat/query
{
  "query": "Explain photosynthesis",
  "language": "en",
  "user_id": "student_123",
  "session_id": "session_456"
}

# Get chat history
GET /api/v1/chat/history/{session_id}
```

### Document Management

```bash
# Upload documents
POST /api/v1/documents/upload

# List documents
GET /api/v1/documents

# Get document details
GET /api/v1/documents/{document_id}

# Delete document
DELETE /api/v1/documents/{document_id}
```

### Quiz Generation

```bash
# Generate quiz
POST /api/v1/quiz/generate
{
  "syllabus_text": "Chapter content...",
  "question_count": 10,
  "question_types": ["mcq", "short_answer"],
  "difficulty": "medium"
}

# Get quiz
GET /api/v1/quiz/{quiz_id}

# Submit answers
POST /api/v1/quiz/{quiz_id}/submit
```

### Study Planner

```bash
# Create study plan
POST /api/v1/planner/create
{
  "user_id": "student_123",
  "exam_dates": ["2025-06-15"],
  "chapters": ["Chapter 1", "Chapter 2"],
  "study_preferences": {
    "session_duration": 60,
    "break_duration": 15
  }
}

# Get study plan
GET /api/v1/planner/{user_id}
```

For complete API documentation, visit: http://localhost:8000/docs

---

## 🔧 Development

### Project Structure

```
eduquill/
├── backend/
│   ├── app/
│   │   ├── api/           # API routes
│   │   ├── core/          # Configuration
│   │   ├── models/        # Database models
│   │   ├── services/      # Business logic
│   │   │   ├── rag/       # RAG engine
│   │   │   ├── llm/       # LLM integration
│   │   │   ├── quiz/      # Quiz generation
│   │   │   ├── grader/    # Auto-grading
│   │   │   └── planner/   # Study planner
│   │   └── utils/         # Helper functions
│   ├── tests/             # Backend tests
│   ├── requirements.txt
│   └── main.py
├── frontend/
│   ├── src/
│   │   ├── components/    # React components
│   │   ├── pages/         # Page components
│   │   ├── hooks/         # Custom hooks
│   │   ├── services/      # API clients
│   │   ├── utils/         # Helper functions
│   │   └── App.jsx
│   ├── public/
│   └── package.json
├── docs/                  # Documentation
├── docker-compose.yml
├── .github/
│   └── workflows/         # CI/CD pipelines
└── README.md
```

### Development Workflow

1. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make changes and commit**
   ```bash
   git add .
   git commit -m "feat: add new feature"
   ```

3. **Push and create PR**
   ```bash
   git push origin feature/your-feature-name
   ```

4. **Code Review Process**
   - Minimum 2 approvals required
   - All tests must pass
   - Documentation must be updated

### Code Style

**Python (Backend):**
- Follow PEP 8
- Use type hints
- Maximum line length: 100 characters
- Run linting: `pylint app/`
- Format code: `black app/`

**JavaScript (Frontend):**
- Follow Airbnb style guide
- Use ESLint and Prettier
- Run linting: `npm run lint`
- Format code: `npm run format`

---

## 🧪 Testing

### Backend Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_rag.py

# Run with verbose output
pytest -v
```

### Frontend Tests

```bash
# Run unit tests
npm run test

# Run with coverage
npm run test:coverage

# Run E2E tests
npm run test:e2e
```

### Test Coverage Requirements

| Component | Target | Critical |
|-----------|--------|----------|
| RAG Pipeline | 85% | 90% |
| LLM Integration | 70% | 80% |
| API Endpoints | 90% | 95% |
| Frontend Components | 75% | 80% |
| Quiz Generator | 80% | 85% |
| Auto-Grader | 85% | 90% |

---

## 🚢 Deployment

### Docker Deployment

```bash
# Build images
docker-compose build

# Deploy to production
docker-compose -f docker-compose.prod.yml up -d

# View logs
docker-compose logs -f

# Scale services
docker-compose up -d --scale backend=3
```

### Manual Deployment

**Backend:**
```bash
# Install production dependencies
pip install -r requirements-prod.txt

# Run with Gunicorn
gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app
```

**Frontend:**
```bash
# Build for production
npm run build

# Serve with Nginx or Apache
```

### Environment Variables (Production)

```env
# Security
DEBUG=false
SECRET_KEY=strong-random-secret-key
ALLOWED_HOSTS=yourdomain.com

# Database
DATABASE_URL=postgresql://user:pass@prod-db:5432/eduquill

# LLM
GROQ_API_KEY=production-api-key
USE_GROQ_FALLBACK=true

# Redis
REDIS_URL=redis://prod-redis:6379/0

# Monitoring
SENTRY_DSN=your-sentry-dsn
```

### Performance Targets

| Metric | Target |
|--------|--------|
| Chat Response Time | < 3 seconds |
| Document Processing | < 10 seconds (per 10 pages) |
| Quiz Generation | < 5 seconds (10 questions) |
| Auto-Grading | < 2 seconds (per quiz) |
| Page Load (FCP) | < 2 seconds |
| API Response (p95) | < 500ms |
| Concurrent Users | 100+ |

---

## 🤝 Contributing

We welcome contributions from the community! Here's how you can help:

### Ways to Contribute

- 🐛 **Report Bugs**: Open an issue with detailed reproduction steps
- 💡 **Suggest Features**: Share your ideas for improvements
- 📝 **Improve Documentation**: Help make our docs clearer
- 🔧 **Submit Pull Requests**: Fix bugs or add new features
- 🌍 **Add Translations**: Help make EduQuill multilingual

### Contribution Guidelines

1. **Fork the repository**
2. **Create a feature branch**
3. **Make your changes** with clear, descriptive commits
4. **Add tests** for new functionality
5. **Update documentation** as needed
6. **Submit a pull request** with a clear description

### Development Principles

- ✅ **Open Source First**: Prioritize open-source technologies
- 🧪 **Test Thoroughly**: Maintain high code quality
- 📚 **Document Well**: Keep documentation up-to-date
- ♿ **Design Inclusively**: Ensure accessibility for all
- 🔒 **Security Matters**: Follow security best practices
- 🌱 **Learn Together**: Support team learning and growth

---

## 👥 Team

**EduQuill Development Team**

- **Team A** - AI Integration & RAG Engine
- **Team B** - Quiz Generation & NLP
- **Team C** - Auto-Grading & Feedback
- **Team D** - Frontend & UX/Accessibility
- **Team E** - Backend Infrastructure & DevOps

**Sprint Lead**: Rotates weekly

**Project Timeline**: 10-Week Development Roadmap (November 2025 - January 2026)

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

### Open Source Technologies
- [Haystack](https://haystack.deepset.ai/) - RAG framework
- [LangChain](https://python.langchain.com/) - LLM application framework
- [Ollama](https://ollama.ai/) - Local LLM inference
- [FastAPI](https://fastapi.tiangolo.com/) - Modern web framework
- [React](https://react.dev/) - UI library
- [ChromaDB](https://www.trychroma.com/) - Vector database

### Research & Models
- Meta AI - Llama 3, M2M100, NLLB
- Mistral AI - Mistral models
- Google - Gemma models
- OpenAI - Whisper speech recognition

### Educational Institutions
- University partners for testing and feedback
- Open educational resources providers

---

## 📞 Support & Contact

- 📧 **Email**: support@eduquill.edu
- 💬 **Discussions**: [GitHub Discussions](https://github.com/your-org/eduquill/discussions)
- 🐛 **Bug Reports**: [GitHub Issues](https://github.com/your-org/eduquill/issues)
- 📖 **Documentation**: [docs.eduquill.edu](https://docs.eduquill.edu)

---

## 🗺️ Roadmap

### Current Sprint (Sprint 1)
- ✅ Project setup and infrastructure
- ✅ Basic RAG pipeline
- 🔄 LLM integration

### Upcoming Features
- 🔮 Advanced analytics with ML insights
- 🌐 Additional language support (Spanish, German, Chinese)
- 📱 Mobile application (iOS & Android)
- 🎮 Gamification and badges
- 🤝 Collaborative study groups
- 📊 Advanced visualization tools

---

## 📊 Project Status

![Build Status](https://img.shields.io/github/workflow/status/your-org/eduquill/CI)
![Coverage](https://img.shields.io/codecov/c/github/your-org/eduquill)
![Version](https://img.shields.io/github/v/release/your-org/eduquill)
![Contributors](https://img.shields.io/github/contributors/your-org/eduquill)
![Last Commit](https://img.shields.io/github/last-commit/your-org/eduquill)

---

<div align="center">

### ⭐ Star us on GitHub — it motivates us a lot!

**Made with ❤️ by the EduQuill Team**

*Empowering Education Through AI*

[Website](https://eduquill.edu) • [Documentation](https://docs.eduquill.edu) • [Demo](https://demo.eduquill.edu)

</div>
