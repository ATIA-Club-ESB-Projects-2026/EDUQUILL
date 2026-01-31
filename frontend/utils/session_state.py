"""
Session State Management Utilities.

This module provides utilities for managing Streamlit session state and persisting user settings.
"""

import streamlit as st
import json
import os
from typing import Any, Dict

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "user_settings.json")

def load_settings_from_disk() -> Dict[str, Any]:
    """Load settings from JSON file."""
    if not os.path.exists(SETTINGS_FILE):
        return {}
    
    try:
        with open(SETTINGS_FILE, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading settings: {e}")
        return {}

def save_settings_to_disk(settings: Dict[str, Any]):
    """Save current persistent settings to JSON file."""
    try:
        current = load_settings_from_disk()
        current.update(settings)
        with open(SETTINGS_FILE, 'w') as f:
            json.dump(current, f, indent=4)
    except Exception as e:
        print(f"Error saving settings: {e}")

def init_session_state():
    """Initialize all session state variables."""
    
    # Load persisted settings
    saved_settings = load_settings_from_disk()
    
    # Default values map (key -> default_value)
    defaults = {
        'authenticated': False,
        'access_token': None,
        'user_info': None,
        'chat_history': [],
        'current_session_id': None,
        'enable_emotion_detection': True, # Default enabled
        # Voice Settings
        'tts_provider': "ElevenLabs (Premium)",
        'elevenlabs_voice': "Elli",
        'voice_mode': "Browser (Standard)",
        # Chat Settings
        'chat_provider': "ollama",
        'chat_model': "llama3",
        'retrieve_k': 3,
        'session_id': "486ce70d" # Default example ID or generated one if needed
    }

    # Initialize state with saved values or defaults
    for key, output_default in defaults.items():
        if key not in st.session_state:
            # Prefer saved setting, then default
            st.session_state[key] = saved_settings.get(key, output_default)
        else:
            # If already in session state (e.g. page reload), leave it be.
            # UNLESS, we want to enforce disk state on first load? 
            # Usually st.session_state persists across reruns, so safe to skip.
            pass

def get_state(key: str, default: Any = None) -> Any:
    """Get value from session state."""
    return st.session_state.get(key, default)

def set_state(key: str, value: Any, persist: bool = False):
    """
    Set value in session state.
    
    Args:
        key: State variable key
        value: Value to set
        persist: whether to save this key to disk
    """
    st.session_state[key] = value
    if persist:
        save_settings_to_disk({key: value})

def persist_state_key(key: str):
    """Save a specific existing state key to disk."""
    if key in st.session_state:
        save_settings_to_disk({key: st.session_state[key]})
