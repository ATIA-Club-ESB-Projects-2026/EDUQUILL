"""
Hands-Free Usage Page.

This page gives a usage-focused view of hands-free voice interactions:
- Activation controls for hands-free mode
- Quick access to latest conversation messages
- Lightweight history view for recent conversations
"""

import sys
from pathlib import Path
from datetime import datetime

# Fix path to allow importing from frontend package
try:
    current_file = Path(__file__).resolve()
    project_root = current_file.parent.parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
except Exception:
    pass

import streamlit as st

from frontend.utils.session_state import init_session_state, persist_state_key


init_session_state()

st.set_page_config(page_title="Hands-Free Usage", page_icon="HF", layout="wide")
st.title("Hands-Free Assistant Usage")
st.caption("Activate the assistant and review your most recent conversations.")


def _ensure_state() -> None:
    if "voice_history" not in st.session_state:
        st.session_state.voice_history = []
    if "conversation_active" not in st.session_state:
        st.session_state.conversation_active = False
    if "voice_mode" not in st.session_state:
        st.session_state.voice_mode = "Browser (Standard)"


def _activate_hands_free() -> None:
    st.session_state.voice_mode = "Local (Hands-Free)"
    st.session_state.conversation_active = True
    persist_state_key("voice_mode")


def _deactivate_hands_free() -> None:
    st.session_state.conversation_active = False


def _preview(text: str, limit: int = 150) -> str:
    value = (text or "").strip()
    if len(value) <= limit:
        return value
    return value[:limit].rstrip() + "..."


def _show_activation_controls() -> None:
    current_mode = st.session_state.get("voice_mode")
    active = st.session_state.get("conversation_active", False)

    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        if st.button("Activate Assistant", use_container_width=True):
            _activate_hands_free()
            st.success("Hands-free mode is active.")
    with c2:
        if st.button("Stop Assistant", use_container_width=True):
            _deactivate_hands_free()
            st.info("Hands-free mode is stopped.")
    with c3:
        st.write(
            f"Mode: `{current_mode}` | Active: `{active}`"
        )

    if st.button("Activate and Open Assistant", use_container_width=True):
        _activate_hands_free()
        if hasattr(st, "switch_page"):
            st.switch_page("pages/6_voice_assistant.py")
        st.info("Hands-free mode is active. Open the Voice Assistant page to continue.")

    st.caption(
        "Use the Voice Assistant page for live microphone interaction. "
        "This page is focused on activation and conversation review."
    )

    if hasattr(st, "page_link"):
        st.page_link("pages/6_voice_assistant.py", label="Open Voice Assistant")


def _show_latest_conversation() -> None:
    history = st.session_state.get("voice_history", [])
    if not history:
        st.info("No voice conversations yet.")
        return

    latest = history[0]
    st.subheader("Latest Conversation")
    st.markdown(f"**User:** {_preview(latest.get('user_text', ''))}")
    st.markdown(f"**Assistant:** {_preview(latest.get('assistant_text', ''))}")

    timing = latest.get("timing", {})
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("ASR", timing.get("ASR", "0ms"))
    m2.metric("RAG", timing.get("RAG", "0ms"))
    m3.metric("TTS", timing.get("TTS", "0ms"))
    m4.metric("Total", timing.get("Total Agent", "0ms"))


def _show_history_list() -> None:
    history = st.session_state.get("voice_history", [])
    st.subheader("Recent Conversations")

    if not history:
        st.caption("Conversation history will appear here after voice interactions.")
        return

    max_items = st.number_input(
        "Show last N conversations",
        min_value=1,
        max_value=100,
        value=min(15, len(history)),
        step=1,
    )

    shown = history[:max_items]
    for idx, item in enumerate(shown, start=1):
        fallback_time = datetime.now().strftime("%H:%M:%S")
        title = f"Conversation {idx} - {item.get('time', fallback_time)}"
        with st.expander(title, expanded=(idx == 1)):
            st.markdown(f"**User (last message):** {_preview(item.get('user_text', ''), 300)}")
            st.markdown(
                f"**Assistant (last message):** {_preview(item.get('assistant_text', ''), 300)}"
            )

            timing = item.get("timing", {})
            st.caption(
                " | ".join(
                    [
                        f"ASR {timing.get('ASR', '0ms')}",
                        f"RAG {timing.get('RAG', '0ms')}",
                        f"TTS {timing.get('TTS', '0ms')}",
                        f"Total {timing.get('Total Agent', '0ms')}",
                    ]
                )
            )


_ensure_state()
_show_activation_controls()
st.divider()
_show_latest_conversation()
st.divider()
_show_history_list()
