"""
Multilingual Chat Page.

This page provides a RAG chatbot interface with automatic language detection
and translation support.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
from utils.api_client import get_api_client
from frontend.utils.session_state import init_session_state
import uuid

# Initialize session state
init_session_state()

st.set_page_config(page_title="EduQuill Multilingual Chat", page_icon="🌐", layout="wide")

st.title("🌐 EduQuill Multilingual AI Chat")
st.write("Ask me anything in your preferred language! I'll understand and respond in the same language.")

# Initialize session state
if 'multilingual_chat_history' not in st.session_state:
    st.session_state.multilingual_chat_history = []

if 'multilingual_session_id' not in st.session_state:
    st.session_state.multilingual_session_id = str(uuid.uuid4())

if 'api_client' not in st.session_state:
    st.session_state.api_client = get_api_client()

# Load supported languages
@st.cache_data
def load_supported_languages():
    client = get_api_client()
    result = client.get_supported_languages()
    return result.get('languages', {'en': 'English'})

supported_languages = load_supported_languages()
language_options = list(supported_languages.keys())
language_names = list(supported_languages.values())

# Sidebar configuration
with st.sidebar:
    st.subheader("⚙️ Chat Settings")
    
    # Language selection
    st.markdown("### 🌐 Language Settings")
    
    # Option 1: Auto-detect
    auto_detect = st.checkbox(
        "Auto-detect language", 
        value=True,
        help="Automatically detect your language from your messages"
    )
    
    # Manual language selection (disabled if auto-detect is on)
    selected_lang = st.selectbox(
        "Your language",
        options=language_options,
        format_func=lambda x: supported_languages[x],
        index=language_options.index('en') if 'en' in language_options else 0,
        disabled=auto_detect,
        help="Select your preferred language (only used if auto-detect is off)"
    )
    
    st.divider()
    
    # LLM settings
    st.markdown("### 🤖 LLM Settings")
    
    provider_type = st.selectbox(
        "LLM Provider",
        options=["ollama", "groq"],
        index=0 if st.session_state.get("chat_provider", "ollama") == "ollama" else 1,
        key="multilingual_provider"
    )
    
    if provider_type == "ollama":
        model_options = [
            "llama3",
            "llama3.2",
            "qwen2.5:14b-instruct",
            "mistral",
            "mixtral",
            "phi3"
        ]
    else:
        model_options = [
            "llama-3.3-70b-versatile",
            "llama-3.1-8b-instant",
            "mixtral-8x7b-32768",
            "gemma-7b-it"
        ]
    
    model = st.selectbox(
        "Model",
        options=model_options,
        index=0,
        key="multilingual_model"
    )
    
    # API key for Groq
    api_key = None
    if provider_type == "groq":
        api_key = st.text_input(
            "Groq API Key",
            type="password",
            help="Get your API key from console.groq.com"
        )
    
    k = st.slider(
        "Documents to retrieve",
        min_value=1,
        max_value=10,
        value=3
    )
    
    st.divider()
    
    # Session info
    st.caption(f"Session ID: `{st.session_state.multilingual_session_id[:8]}...`")
    
    # Clear chat button
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.multilingual_chat_history = []
        st.session_state.multilingual_session_id = str(uuid.uuid4())
        st.rerun()
    
    # Check backend status
    st.divider()
    if st.session_state.api_client.health_check():
        st.success("✅ Backend connected")
    else:
        st.error("❌ Backend not available")
        st.info("Run: `uvicorn backend.main:app --reload`")

# Display chat history
for message in st.session_state.multilingual_chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        
        # Show translation info and sources for assistant messages
        if message["role"] == "assistant" and message.get("metadata"):
            metadata = message["metadata"]
            
            # Show language info
            if metadata.get('needs_translation'):
                col1, col2 = st.columns(2)
                with col1:
                    st.caption(f"🌐 Original: {metadata.get('original_query', '')[:100]}...")
                with col2:
                    st.caption(f"📝 English query: {metadata.get('translated_query', '')[:100]}...")
            
            # Show sources
            if metadata.get("sources"):
                with st.expander("📚 Sources", expanded=False):
                    for i, source in enumerate(metadata["sources"], 1):
                        st.markdown(f"**Source {i}**: {source.get('title', 'Unknown')}")
                        st.caption(source.get('text', '')[:200] + "...")
                        st.caption(f"Score: {source.get('score', 0):.4f}")
                        st.divider()

# Chat input
if user_input := st.chat_input("Ask a question in any language..."):
    # Add user message to history
    st.session_state.multilingual_chat_history.append({
        "role": "user",
        "content": user_input
    })
    
    # Display user message
    with st.chat_message("user"):
        st.markdown(user_input)
    
    # Get response from API
    with st.chat_message("assistant"):
        with st.spinner("Thinking... (detecting language, translating if needed)"):
            
            # Determine user language
            user_lang = None if auto_detect else selected_lang
            
            # Call multilingual chat endpoint
            response = st.session_state.api_client.multilingual_chat(
                query=user_input,
                session_id=st.session_state.multilingual_session_id,
                user_lang=user_lang,
                k=k,
                model=model,
                provider_type=provider_type,
                api_key=api_key
            )
            
            answer = response.get("response", "Sorry, I couldn't generate a response.")
            sources = response.get("sources", [])
            metadata = {
                'needs_translation': response.get('needs_translation', False),
                'original_query': response.get('original_query'),
                'translated_query': response.get('translated_query'),
                'user_lang': response.get('user_lang'),
                'sources': sources
            }
            
            # Display answer
            st.markdown(answer)
            
            # Show translation info if applicable
            if metadata['needs_translation'] and metadata.get('original_query'):
                st.caption(f"🌐 Translated from: {metadata['original_query']}")
            
            # Display sources
            if sources:
                with st.expander("📚 Sources", expanded=False):
                    for i, source in enumerate(sources, 1):
                        st.markdown(f"**Source {i}**: {source.get('title', 'Unknown')}")
                        st.caption(source.get('text', '')[:200] + "...")
                        st.caption(f"Score: {source.get('score', 0):.4f}")
                        st.divider()
            
            # Add assistant message to history
            st.session_state.multilingual_chat_history.append({
                "role": "assistant",
                "content": answer,
                "metadata": metadata
            })