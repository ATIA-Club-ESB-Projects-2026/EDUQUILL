# 🚀 EduQuill Quick Start Guide

This guide will help you get EduQuill up and running quickly.

## ⚡ Quick Setup (5 minutes)

### 1. Prerequisites Check

Make sure you have:
- ✅ Python 3.8 or higher
- ✅ Git installed
- ✅ Text editor (VS Code recommended)

### 2. Clone and Setup

```bash
# Already done! You're in the EduQuill directory
cd EduQuill

# Create virtual environment
python -m venv venv

# Activate it
# Windows PowerShell:
venv\Scripts\Activate.ps1
# Windows CMD:
venv\Scripts\activate.bat
# Linux/Mac:
source venv/bin/activate
```

### 3. Install Dependencies

```bash
# Backend dependencies
cd backend
pip install -r requirements.txt

# Frontend dependencies
cd ../frontend
pip install -r requirements.txt
```

### 4. Configure Environment

```bash
# Copy example environment file
cd ..
copy .env.example .env  # Windows
# cp .env.example .env  # Linux/Mac

# Edit .env with your preferred text editor
notepad .env  # or code .env for VS Code
```

**Minimum required configuration:**
```env
# LLM Provider - Choose ONE:
LLM_PROVIDER=ollama  # For local (recommended for testing)
# LLM_PROVIDER=groq  # For cloud (faster, requires API key)

# If using Ollama (local):
OLLAMA_BASE_URL=http://localhost:11434

# If using Groq (cloud):
# GROQ_API_KEY=your_api_key_here

# Vector Store
VECTOR_STORE_TYPE=chromadb
VECTOR_STORE_PATH=./data/vector_store

# Auth Secret (change this!)
SECRET_KEY=your-secret-key-change-in-production
```

### 5. Set Up LLM (Choose One)

#### Option A: Local LLM with Ollama (Recommended for Development)

```bash
# Download Ollama from https://ollama.ai
# Then run:
ollama pull llama3.1
# or
ollama pull mistral
```

#### Option B: Cloud LLM with Groq (Faster)

1. Sign up at https://console.groq.com
2. Get your API key
3. Add to `.env`: `GROQ_API_KEY=your_key_here`
4. Set `LLM_PROVIDER=groq`

### 6. Run the Application

#### Terminal 1 - Backend:
```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### Terminal 2 - Frontend:
```bash
cd frontend
streamlit run app.py
```

### 7. Access the Application

- 🌐 Frontend: http://localhost:8501
- 📡 API Docs: http://localhost:8000/docs
- 📖 API ReDoc: http://localhost:8000/redoc

## 📝 First Steps

### Test the RAG Pipeline

1. **Upload a document:**
   - Go to "Document Management" page
   - Upload a PDF, DOCX, or TXT file
   - Wait for processing

2. **Chat with AI:**
   - Go to "Chat" page
   - Ask a question about your document
   - View sources in the response

### Generate a Quiz

1. Go to "Quiz Generator"
2. Enter a topic or select documents
3. Configure quiz settings
4. Generate and view the quiz

## 🔧 Development Workflow

### Working on Backend

1. **Create a new feature:**
```bash
# Start in backend directory
cd backend

# Edit files with TODO comments
# Example: backend/agents/rag_agent.py
```

2. **Test your changes:**
```bash
# Run tests
pytest

# Start server with reload
uvicorn main:app --reload
```

3. **Check API docs:**
- Open http://localhost:8000/docs
- Test endpoints interactively

### Working on Frontend

1. **Create/edit pages:**
```bash
cd frontend/pages
# Edit existing pages or create new ones
```

2. **Test changes:**
- Streamlit auto-reloads on file changes
- Refresh browser to see updates

## 📚 Key Files to Start With

### For RAG Implementation:
1. `backend/services/document_processor.py` - Document upload
2. `backend/services/chunking.py` - Text splitting
3. `backend/services/embeddings.py` - Embedding generation
4. `backend/services/vector_store.py` - Vector database
5. `backend/agents/rag_agent.py` - RAG chatbot logic

### For Quiz Generation:
1. `backend/agents/quiz_agent.py` - Quiz generation logic
2. `backend/api/routes/quiz.py` - Quiz API endpoints
3. `frontend/pages/2_quiz_generator.py` - Quiz UI

## 🐛 Common Issues

### Issue: "Module not found"
**Solution:** 
```bash
# Make sure virtual environment is activated
# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: "Port already in use"
**Solution:**
```bash
# Change port in command:
uvicorn main:app --reload --port 8001
# or
streamlit run app.py --server.port 8502
```

### Issue: "Ollama connection failed"
**Solution:**
```bash
# Make sure Ollama is running:
ollama serve
# In another terminal, pull a model:
ollama pull llama3.1
```

### Issue: "Vector store error"
**Solution:**
```bash
# Clear vector store and restart:
rm -rf data/vector_store/*  # Linux/Mac
# or manually delete files in data/vector_store/
```

## 📖 Next Steps

1. **Read the guides:**
   - [Development Guide](docs/DEVELOPMENT_GUIDE.md)
   - [Project Structure](docs/PROJECT_STRUCTURE.md)

2. **Start implementing:**
   - Pick a TODO from the code comments
   - Implement the feature
   - Test it
   - Commit your changes

3. **Team collaboration:**
   ```bash
   # Create feature branch
   git checkout -b feature/your-feature
   
   # Commit changes
   git add .
   git commit -m "feat: implement your feature"
   
   # Push to remote
   git push origin feature/your-feature
   ```

4. **Ask for help:**
   - Check documentation
   - Ask team members
   - Create GitHub issue

## 🎯 Team Assignments

Based on the project structure, here's how teams can divide work:

### Team 1: RAG Pipeline
- Document processing
- Chunking and embeddings
- Vector store setup
- Retrieval service

### Team 2: Core Agents
- RAG agent implementation
- Quiz generator agent
- Assessment agent

### Team 3: Advanced Agents
- Study plan agent
- Recommendation agent
- Voice agent
- Translation agent

### Team 4: API Layer
- API endpoints
- Authentication
- Error handling
- API testing

### Team 5: Frontend
- Streamlit pages
- UI components
- API integration
- User experience

## ✅ Checklist for First Day

- [ ] Repository cloned
- [ ] Virtual environment created
- [ ] Dependencies installed
- [ ] .env file configured
- [ ] LLM set up (Ollama or Groq)
- [ ] Backend running successfully
- [ ] Frontend running successfully
- [ ] Uploaded test document
- [ ] Generated embeddings
- [ ] Asked first question to chatbot
- [ ] Read development guide
- [ ] Understand project structure
- [ ] Picked first task to work on

## 💡 Tips

1. **Start small:** Begin with one component, understand it fully
2. **Use the docs:** API documentation at /docs is your friend
3. **Test often:** Run tests after each change
4. **Commit frequently:** Small, meaningful commits
5. **Ask questions:** Better to ask than to guess
6. **Read TODOs:** All files have detailed TODO comments

## 🎉 You're Ready!

You now have:
- ✅ Complete project structure
- ✅ All necessary files with guidance
- ✅ Environment configured
- ✅ Development tools ready
- ✅ Clear next steps

Start coding and build something amazing! 🚀

---

**Need Help?**
- 📖 Check [Development Guide](docs/DEVELOPMENT_GUIDE.md)
- 🏗️ Review [Project Structure](docs/PROJECT_STRUCTURE.md)
- 💬 Ask your team
- 🐛 Create GitHub issue

**Happy Coding!** 👨‍💻👩‍💻
