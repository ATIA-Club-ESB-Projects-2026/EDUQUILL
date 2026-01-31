"""
Main Streamlit Application.

This is the main entry point for the Streamlit frontend.
Run with: streamlit run frontend/app.py
"""

import sys
from pathlib import Path

# Fix path to allow importing from frontend package
try:
    current_file = Path(__file__).resolve()
    project_root = current_file.parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
except Exception:
    pass

import streamlit as st

# Configure Streamlit page
st.set_page_config(
    page_title="EduQuill - AI Learning Assistant",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
from frontend.utils.session_state import init_session_state
init_session_state()

if 'initialized' not in st.session_state:
    st.session_state.initialized = True

# Main page content
st.title("📚 Welcome to EduQuill")
st.subheader("Your AI-powered learning companion")

st.markdown("""
EduQuill is an open-source AI-powered learning assistant that helps students and teachers 
with personalized tutoring, quiz generation, and study planning.

---

### 🚀 Getting Started

1. **📄 Upload Documents** - Go to the Documents page and upload your course materials (PDFs)
2. **💬 Ask Questions** - Use the Chat page to ask questions about your uploaded content
3. **📝 Generate Quizzes** - Create quizzes based on your materials (coming soon)

---

### ✨ Features

| Feature | Description | Status |
|---------|-------------|--------|
| 💬 **AI Chat** | Ask questions about your documents | ✅ Ready |
| 📄 **Document Upload** | Upload and index PDF files | ✅ Ready |
| 🧠 **RAG Pipeline** | Context-aware answers from your materials | ✅ Ready |
| 📝 **Quiz Generator** | Auto-generate quizzes | 🔜 Coming Soon |
| 📅 **Study Plans** | Personalized study schedules | 🔜 Coming Soon |
| 🎤 **Voice Assistant** | Speech-to-text interaction | 🔜 Coming Soon |

---

### 🛠️ Quick Setup

**1. Start the backend:**
```bash
cd EduQuill
uvicorn backend.main:app --reload --port 8000
```

**2. Start Ollama (for local LLM):**
```bash
ollama serve
ollama pull llama3
```

**3. Use the sidebar** to navigate to different features.

---
""")

# Sidebar info
with st.sidebar:
    st.markdown("### 🎓 EduQuill")
    st.caption("AI Learning Assistant v1.0")
    
    st.divider()
    
    st.markdown("### 📌 Navigation")
    st.markdown("Use the sidebar above to navigate to:")
    st.markdown("- **💬 Chat** - Ask questions about your documents")
    st.markdown("- **📄 Documents** - Upload and manage files")
    
    st.divider()
    
    st.markdown("### ⚙️ Configuration")
    st.info("""
    **Backend**: `localhost:8000`  
    **LLM**: Ollama / Groq
    """)
    
    st.divider()
    
    st.caption("Built with ❤️ using Streamlit + FastAPI")

