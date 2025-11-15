"""
Chat Message Component.

Reusable component for displaying chat messages.

TODO:
- Create chat message UI component
- Add styling for user/assistant messages
- Implement source display
- Add copy functionality
"""

# import streamlit as st
# from typing import Dict, List, Optional

# def chat_message(role: str, content: str, sources: Optional[List[Dict]] = None):
#     """
#     Display a chat message.
    
#     Args:
#         role: Message role (user/assistant)
#         content: Message content
#         sources: Optional list of sources
#     """
#     with st.chat_message(role):
#         st.write(content)
        
#         if sources:
#             with st.expander("📚 Sources"):
#                 for source in sources:
#                     st.markdown(f"**{source['document_name']}**")
#                     st.caption(source['chunk_text'][:200] + "...")
#                     st.caption(f"Relevance: {source['relevance_score']:.2f}")

# TODO: Implement chat message component
# TODO: Add styling
# TODO: Add interactive elements
