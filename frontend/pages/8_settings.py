"""
Settings Page.

This page allows users to configure app settings and preferences.

TODO:
- Display user profile settings
- Add language preferences
- Configure notification settings
- Add theme customization
- Display API usage statistics
- Add data export/import options
"""

import sys
from pathlib import Path

# Add project root to sys.path to ensure 'frontend' package is resolvable
# Structure: EduQuill/frontend/pages/8_settings.py
# We want to add 'EduQuill' to sys.path
try:
    current_file = Path(__file__).resolve()
    project_root = current_file.parent.parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
except Exception as e:
    print(f"Error setting up path: {e}")

import streamlit as st
from frontend.utils.api_client import APIClient
from frontend.utils.session_state import init_session_state, persist_state_key

# Initialize session state to load settings from disk if not already loaded
init_session_state()

st.title("⚙️ Settings")
st.write("Customize your EduQuill experience")

# TODO: User Profile Section
# st.subheader("👤 User Profile")
# with st.form("profile_form"):
#     name = st.text_input("Full Name")
#     email = st.text_input("Email")
#     role = st.selectbox("Role", ["Student", "Teacher"])
    
#     if st.form_submit_button("Update Profile"):
#         # Update user profile
#         pass

# TODO: Language Settings
# st.subheader("🌐 Language Preferences")
# interface_language = st.selectbox(
#     "Interface Language",
#     ["English", "Spanish", "French", "German", "Chinese"]
# )
# default_translation_language = st.selectbox(
#     "Default Translation Language",
#     ["English", "Spanish", "French", "German", "Chinese"]
# )

# TODO: Notification Settings
# st.subheader("🔔 Notifications")
# email_notifications = st.checkbox("Email Notifications")
# study_reminders = st.checkbox("Study Plan Reminders")
# quiz_reminders = st.checkbox("Quiz Reminders")

# Chat Settings
st.subheader("⚙️ Chat Settings")

def on_chat_change():
    persist_state_key("chat_provider")
    persist_state_key("chat_model")
    persist_state_key("retrieve_k")

col1, col2 = st.columns(2)

with col1:
    chat_provider = st.selectbox(
        "LLM Provider",
        ["ollama", "groq"],
        index=0 if st.session_state.get("chat_provider", "ollama") == "ollama" else 1,
        key="chat_provider",
        on_change=on_chat_change
    )

with col2:
    # Model selection based on provider (Matching logic from 1_chat.py)
    if chat_provider == "ollama":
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

    current_model = st.session_state.get("chat_model", "llama3")
    try:
        model_index = model_options.index(current_model)
    except ValueError:
        model_index = 0

    chat_model = st.selectbox(
        "Model",
        options=model_options,
        index=model_index,
        key="chat_model",
        on_change=on_chat_change
    )

retrieve_k = st.slider(
    "Documents to retrieve",
    min_value=1,
    max_value=10,
    value=st.session_state.get("retrieve_k", 3),
    key="retrieve_k",
    on_change=on_chat_change
)

st.caption(f"Session ID: {st.session_state.get('session_id', 'Unknown')}")

# TODO: Theme Settings
# st.subheader("🎨 Appearance")
# theme = st.selectbox("Theme", ["Light", "Dark", "Auto"])

# TODO: Data Management
# st.subheader("💾 Data Management")
# col1, col2 = st.columns(2)
# with col1:
#     if st.button("Export My Data"):
#         # Export user data
#         pass
# with col2:
#     if st.button("Clear Chat History"):
#         # Clear all chat history
#         pass

# TODO: Account Settings
# st.subheader("🔐 Account")
# with st.expander("Change Password"):
#     with st.form("password_form"):
#         current_password = st.text_input("Current Password", type="password")
#         new_password = st.text_input("New Password", type="password")
#         confirm_password = st.text_input("Confirm Password", type="password")
        
#         if st.form_submit_button("Change Password"):
#             # Update password
#             pass

# Voice Assistant Settings
st.subheader("🎤 Voice Assistant Settings")

from frontend.utils.session_state import persist_state_key

def on_emotion_change():
    persist_state_key("enable_emotion_detection")

enable_emotion = st.toggle(
    "Enable Emotion Detection", 
    value=st.session_state.get("enable_emotion_detection", True),
    help="Allow the AI to analyze your voice tone and adapt responses accordingly.",
    key="enable_emotion_detection",
    on_change=on_emotion_change
)

# TODO: Usage Statistics
# st.subheader("📊 Usage Statistics")
# # Display API usage, tokens consumed, etc.
