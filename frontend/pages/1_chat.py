"""
Chat Page.

This page provides the main RAG chatbot interface.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
from utils.api_client import get_api_client
from frontend.utils.session_state import init_session_state
import uuid

# Initialize session state (loads settings from disk)
init_session_state()

st.set_page_config(page_title="EduQuill Chat", page_icon="💬", layout="wide")

st.title("💬 EduQuill AI Chat")
st.write("Ask me anything about your course materials!")

# Initialize session state
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

if 'session_id' not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if 'api_client' not in st.session_state:
    st.session_state.api_client = get_api_client()

# Sidebar configuration
with st.sidebar:
    st.subheader("⚙️ Chat Settings")
    
    # Initialize global settings update from this page
    from frontend.utils.session_state import persist_state_key

    def on_provider_change():
        persist_state_key("chat_provider")

    def on_model_change():
        persist_state_key("chat_model")

    def on_k_change():
        persist_state_key("retrieve_k")

    # Provider selection
    provider_type = st.selectbox(
        "LLM Provider",
        options=["ollama", "groq"],
        index=0 if st.session_state.get("chat_provider", "ollama") == "ollama" else 1,
        help="Choose between local (Ollama) or cloud (Groq) LLM",
        key="chat_provider",
        on_change=on_provider_change
    )
    
    # Model selection based on provider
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
    
    # Currently selected model from settings
    current_model = st.session_state.get("chat_model", "llama3")
    
    # If the current model isn't in the list (e.g. custom typed in settings), add it temporarily or default to index 0
    try:
        model_index = model_options.index(current_model)
    except ValueError:
        model_index = 0

    model = st.selectbox(
        "Model",
        options=model_options,
        index=model_index,
        key="chat_model",
        on_change=on_model_change
    )
    
    # API key for Groq
    api_key = None
    if provider_type == "groq":
        api_key = st.text_input(
            "Groq API Key",
            type="password",
            help="Get your API key from console.groq.com",
            key="groq_api_key" # Optionally persist this too? Security risk. Let's not persist key to disk for now.
        )
    
    # Number of documents to retrieve
    k = st.slider(
        "Documents to retrieve",
        min_value=1,
        max_value=10,
        value=st.session_state.get("retrieve_k", 3),
        help="Number of relevant document chunks to use as context",
        key="retrieve_k",
        on_change=on_k_change
    )
    
    st.divider()
    
    # Session info
    st.caption(f"Session ID: `{st.session_state.session_id[:8]}...`")
    
    # Clear chat button
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.chat_history = []
        st.session_state.api_client.clear_chat_history(st.session_state.session_id)
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()
    
    # Check backend status
    st.divider()
    if st.session_state.api_client.health_check():
        st.success("✅ Backend connected")
    else:
        st.error("❌ Backend not available")
        st.info("Run: `uvicorn backend.main:app --reload`")

# Display chat history
for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        
        # Show sources for assistant messages
        if message["role"] == "assistant" and message.get("sources"):
            with st.expander("📚 Sources", expanded=False):
                for i, source in enumerate(message["sources"], 1):
                    st.markdown(f"**Source {i}**: {source.get('title', 'Unknown')}")
                    st.caption(source.get('text', '')[:200] + "...")
                    st.caption(f"Score: {source.get('score', 0):.4f}")
                    st.divider()

# Chat input
if user_input := st.chat_input("Ask a question about your documents..."):
    # Add user message to history
    st.session_state.chat_history.append({
        "role": "user",
        "content": user_input
    })
    
    # Display user message
    with st.chat_message("user"):
        st.markdown(user_input)
    
    # Get response from API
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            response = st.session_state.api_client.send_message(
                message=user_input,
                session_id=st.session_state.session_id,
                k=k,
                model=model,
                provider_type=provider_type,
                api_key=api_key
            )
            
            answer = response.get("answer", "Sorry, I couldn't generate a response.")
            sources = response.get("sources", [])
            
            # Display answer
            st.markdown(answer)
            
            # Display sources
            if sources:
                with st.expander("📚 Sources", expanded=False):
                    for i, source in enumerate(sources, 1):
                        st.markdown(f"**Source {i}**: {source.get('title', 'Unknown')}")
                        st.caption(source.get('text', '')[:200] + "...")
                        st.caption(f"Score: {source.get('score', 0):.4f}")
                        st.divider()
            
            # Add assistant message to history
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": answer,
                "sources": sources
            })
