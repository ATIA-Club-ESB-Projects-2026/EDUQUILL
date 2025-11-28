"""
Document Management Page.

This page allows users to upload and manage documents in the knowledge base.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
from utils.api_client import get_api_client

st.set_page_config(page_title="EduQuill Documents", page_icon="📚", layout="wide")

st.title("📚 Document Management")
st.write("Upload and manage your learning materials")

# Initialize API client
if 'api_client' not in st.session_state:
    st.session_state.api_client = get_api_client()

# Check backend connection
with st.sidebar:
    st.subheader("📡 Connection Status")
    if st.session_state.api_client.health_check():
        st.success("✅ Backend connected")
    else:
        st.error("❌ Backend not available")
        st.info("Run: `uvicorn backend.main:app --reload`")
    
    st.divider()
    
    # Refresh button
    if st.button("🔄 Refresh Documents", use_container_width=True):
        st.rerun()

# Document upload section
st.subheader("📤 Upload Documents")

with st.expander("Upload New Documents", expanded=True):
    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type=["pdf"],
        help="Upload PDF documents to add to your knowledge base"
    )
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        if uploaded_file:
            st.info(f"Selected: **{uploaded_file.name}** ({uploaded_file.size / 1024:.1f} KB)")
    
    with col2:
        if st.button("📥 Upload & Index", disabled=not uploaded_file, use_container_width=True):
            if uploaded_file:
                with st.spinner("Uploading and indexing document..."):
                    result = st.session_state.api_client.upload_document(uploaded_file)
                    
                    if "error" in result:
                        st.error(f"Upload failed: {result['error']}")
                    else:
                        st.success(f"✅ Document uploaded successfully!")
                        st.caption(f"Document ID: `{result.get('doc_id', 'Unknown')}`")
                        st.rerun()

st.divider()

# Document library section
st.subheader("📖 Document Library")

# Fetch documents
documents_response = st.session_state.api_client.list_documents()

if "error" in documents_response:
    st.error(f"Failed to fetch documents: {documents_response['error']}")
else:
    documents = documents_response.get("documents", [])
    total = documents_response.get("total", 0)
    
    # Display stats
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Documents", total)
    with col2:
        st.metric("Status", "Ready")
    with col3:
        st.metric("Format", "PDF")
    
    st.divider()
    
    if not documents:
        st.info("📭 No documents uploaded yet. Upload a PDF to get started!")
    else:
        # Display documents in a table-like format
        for doc in documents:
            with st.container():
                col1, col2, col3 = st.columns([4, 2, 1])
                
                with col1:
                    st.markdown(f"📄 **{doc.get('filename', 'Unknown')}**")
                    st.caption(f"ID: `{doc.get('doc_id', 'Unknown')[:8]}...`")
                
                with col2:
                    st.caption("✅ Indexed")
                
                with col3:
                    if st.button("🗑️", key=f"delete_{doc.get('doc_id')}", help="Delete document"):
                        with st.spinner("Deleting..."):
                            result = st.session_state.api_client.delete_document(doc.get('doc_id'))
                            if "error" in result:
                                st.error(f"Delete failed: {result['error']}")
                            else:
                                st.success("Document deleted!")
                                st.rerun()
                
                st.divider()

# Help section
with st.expander("ℹ️ How to use"):
    st.markdown("""
    ### Getting Started
    
    1. **Upload Documents**: Click "Upload New Documents" and select a PDF file
    2. **Wait for Indexing**: The system will process and index your document
    3. **Ask Questions**: Go to the Chat page and ask questions about your documents
    
    ### Supported Formats
    
    Currently, EduQuill supports:
    - PDF files (`.pdf`)
    
    ### Tips
    
    - Upload course materials, textbooks, or lecture notes
    - The AI will only answer questions based on uploaded content
    - For best results, upload clear, text-based PDFs
    """)
