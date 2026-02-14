"""
Voice Assistant Page.

This page provides voice-based interaction with the AI assistant.
"""

import sys
from pathlib import Path

# Fix path to allow importing from frontend package
try:
    current_file = Path(__file__).resolve()
    project_root = current_file.parent.parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
except Exception:
    pass

import streamlit as st
import base64
import time
import tempfile
import pygame
from datetime import datetime
from streamlit_mic_recorder import mic_recorder
from frontend.utils.session_state import init_session_state, persist_state_key
from frontend.utils.voice_manager import VoiceManager

# Initialize session state (loads settings from disk)
init_session_state()

st.set_page_config(page_title="Voice Assistant", page_icon="🎤")
st.title("🎤 Voice Assistant")

# --- Helper Functions ---
def on_mode_change():
    persist_state_key("voice_mode")

def on_tts_change():
    st.session_state.tts_provider = st.session_state.tts_provider_radio
    persist_state_key("tts_provider")

def on_voice_change():
    st.session_state.elevenlabs_voice = st.session_state.elevenlabs_voice_select
    persist_state_key("elevenlabs_voice")

def render_sidebar():
    with st.sidebar:
        st.header("Settings")
        
        # Mode Selection
        mode_options = ["Browser (Standard)", "Local (Hands-Free)"]
        current_mode = st.session_state.get("voice_mode", "Browser (Standard)")
        try:
            mode_index = mode_options.index(current_mode)
        except ValueError:
            mode_index = 0

        mode = st.radio(
            "Mode", 
            mode_options, 
            index=mode_index,
            key="voice_mode",
            on_change=on_mode_change
        )
        
        st.info("""
        **Browser Mode**: Works everywhere. Manual start/stop.
        **Local Mode**: Uses server microphone. Hands-free.
        """)
        
        if mode == "Local (Hands-Free)":
            st.warning("⚠️ For Barge-In: Use HEADPHONES!")
        
        st.divider()
        st.subheader("Text-to-Speech Settings")
        
        # Initialize defaults if missing
        if "tts_provider" not in st.session_state:
            st.session_state.tts_provider = "ElevenLabs (Premium)"
        if "elevenlabs_voice" not in st.session_state:
            st.session_state.elevenlabs_voice = "Elli"
        
        # TTS Provider
        current_provider_index = 0 if st.session_state.get("tts_provider", "ElevenLabs (Premium)") == "ElevenLabs (Premium)" else 1
        st.radio(
            "TTS Provider",
            ["ElevenLabs (Premium)", "gTTS (Basic)"],
            index=current_provider_index,
            help="ElevenLabs: High-quality voices. gTTS: Free.",
            key="tts_provider_radio",
            on_change=on_tts_change
        )
        
        # Voice Selection
        if st.session_state.get("tts_provider") == "ElevenLabs (Premium)":
            voice_options = ["Elli", "Rachel", "Adam", "Antoni", "Bella", "Josh", "Arnold", "Sam"]
            current_voice = st.session_state.get("elevenlabs_voice", "Elli")
            current_index = voice_options.index(current_voice) if current_voice in voice_options else 0
            
            st.selectbox(
                "Voice",
                voice_options,
                index=current_index,
                key="elevenlabs_voice_select",
                on_change=on_voice_change
            )
        
        return mode

# --- Playback ---
def autoplay_audio_browser(audio_bytes):
    """Browser-based playback (Standard Mode)"""
    b64 = base64.b64encode(audio_bytes).decode()
    md = f"""
        <audio controls autoplay>
        <source src="data:audio/mp3;base64,{b64}" type="audio/mp3">
        </audio>
    """
    st.markdown(md, unsafe_allow_html=True)

# --- Core Logic ---
# --- Core Logic ---
def process_pipeline(audio_bytes, filename="recording.wav"):
    """
    Full pipeline: Audio -> Backend Agent (VoiceAgent) -> Audio
    """
    st.session_state.processing = True
    
    try:
        with st.status("Conversing with Agent...", expanded=True) as status:
            # Prepare settings
            session_id = "streamlit_user"
            provider = "elevenlabs" if st.session_state.tts_provider == "ElevenLabs (Premium)" else "gtts"
            voice = st.session_state.elevenlabs_voice if provider == "elevenlabs" else "Elli"
            
            # CALL BACKEND ORCHESTRATOR
            status.write("📡 Sending audio to Voice Agent...")
            result = VoiceManager.converse(
                audio_bytes=audio_bytes,
                session_id=session_id,
                tts_provider=provider,
                voice=voice
            )
            
            if not result or "error" in result:
                msg = result.get("error", "Unknown error") if result else "No response"
                status.update(label="Error in conversation", state="error")
                st.error(f"Agent Error: {msg}")
                return None

            # Extract Data
            user_text = result.get("user_text", "")
            assistant_text = result.get("assistant_text", "")
            metrics = result.get("metrics", {})
            paralinguistics = result.get("paralinguistics", {})
            audio_response = result.get("audio_response")
            
            # Display Progress
            status.write(f"📝 You: \"{user_text}\"")
            status.write(f"🤖 AI: \"{assistant_text}\"")
            
            status.update(label="Done!", state="complete", expanded=False)
            
            # Format Metrics for UI
            final_metrics = {
                "ASR": f"{metrics.get('asr', 0):.0f}ms",
                "RAG": f"{metrics.get('rag', 0):.0f}ms",
                "Prosody": f"{metrics.get('prosody', 0):.0f}ms",
                "TTS": f"{metrics.get('tts', 0):.0f}ms",
                "Total Agent": f"{metrics.get('total_conversation', 0):.0f}ms",
            }

            rag_detail = metrics.get("rag_detail", {}) or {}
            tts_detail = metrics.get("tts_detail", {}) or {}
            detail_metrics = {
                "Audio Decode": f"{metrics.get('audio_decode_ms', 0):.0f}ms",
                "Audio Preprocess": f"{metrics.get('audio_preprocess_ms', 0):.0f}ms",
                "Model Load": f"{metrics.get('model_load_ms', 0):.0f}ms",
                "Audio Pipeline Total": f"{metrics.get('audio_pipeline_total', 0):.0f}ms",
                "Overhead": f"{metrics.get('overhead', 0):.0f}ms",
                "File Read": f"{metrics.get('upload_read_ms', 0):.0f}ms",
                "Temp File Write": f"{metrics.get('temp_file_write_ms', 0):.0f}ms",
                "Temp File IO Total": f"{metrics.get('temp_file_io_ms', 0):.0f}ms",
                "Temp File Cleanup": f"{metrics.get('temp_file_cleanup_ms', 0):.0f}ms",
                "Base64 Encode": f"{metrics.get('audio_base64_ms', 0):.0f}ms",
            }
            if rag_detail:
                detail_metrics.update(
                    {
                        "Chroma Init": f"{rag_detail.get('chroma_init_ms', 0):.0f}ms",
                        "Ollama Embed": f"{rag_detail.get('query_embedding_ms', 0):.0f}ms",
                        "Chroma Query": f"{rag_detail.get('chroma_query_ms', 0):.0f}ms",
                        "Context Build": f"{rag_detail.get('context_build_ms', 0):.0f}ms",
                        "Context Chars (raw)": f"{rag_detail.get('context_chars_before', 0):.0f}",
                        "Context Chars (final)": f"{rag_detail.get('context_chars_after', 0):.0f}",
                        "Context Chunks": f"{rag_detail.get('context_chunks', 0):.0f}",
                        "History Retrieval": f"{rag_detail.get('history_retrieval_ms', 0):.0f}ms",
                        "Prompt Build": f"{rag_detail.get('prompt_build_ms', 0):.0f}ms",
                        "Ollama TTFT": f"{rag_detail.get('llm_time_to_first_token_ms', 0):.0f}ms",
                        "Ollama Chat": f"{rag_detail.get('llm_total_ms', 0):.0f}ms",
                        "Ollama Output Chars": f"{rag_detail.get('llm_output_chars', 0):.0f}",
                        "Ollama Chars/s": f"{rag_detail.get('llm_output_chars_per_sec', 0):.1f}",
                        "Ollama Tokens (est)": f"{rag_detail.get('llm_output_tokens_est', 0):.1f}",
                        "Ollama Tokens/s (est)": f"{rag_detail.get('llm_output_tokens_per_sec_est', 0):.1f}",
                    }
                )
            if tts_detail:
                detail_metrics["TTS Provider"] = tts_detail.get("tts_provider", "unknown")
                detail_metrics["TTS Provider Time"] = f"{tts_detail.get('tts_provider_ms', 0):.0f}ms"

            # Save to history
            entry = {
                "user_text": user_text,
                "assistant_text": assistant_text,
                "metrics": paralinguistics,
                "timing": final_metrics,
                "timing_detail": detail_metrics,
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "audio_resp": audio_response
            }
            st.session_state.voice_history.insert(0, entry)
            return entry

    except Exception as e:
        st.error(f"Pipeline error: {e}")
        return None
    finally:
        st.session_state.processing = False

# --- Main UI ---
mode = render_sidebar() # Render sidebar and get mode

# Initialization
if "voice_history" not in st.session_state:
    st.session_state.voice_history = []
if "processing" not in st.session_state:
    st.session_state.processing = False
if "conversation_active" not in st.session_state:
    st.session_state.conversation_active = False

# Auto-start logic
if mode == "Local (Hands-Free)" and not st.session_state.conversation_active:
    st.session_state.conversation_active = True

col1, col2 = st.columns([1, 1])

# LEFT COLUMN: INPUT
with col1:
    st.subheader("Input")
    
    if mode == "Browser (Standard)":
        st.write("Click microphone to start/stop recording.")
        audio_data = mic_recorder(
            start_prompt="🎙️ Start Recording",
            stop_prompt="🛑 Stop Recording",
            key='recorder_main'
        )

        if audio_data:
            last_audio = st.session_state.get("last_audio_bytes")
            current_audio = audio_data['bytes']
            
            if last_audio != current_audio:
                st.session_state.last_audio_bytes = current_audio
                entry = process_pipeline(current_audio)
                if entry and entry.get("audio_resp"):
                    autoplay_audio_browser(entry["audio_resp"])

    else: # Local Mode
        st.write("Hands-Free Continuous Mode")
        stop_btn = st.button("Stop Conversation")
        
        if stop_btn:
            st.session_state.conversation_active = False
            st.rerun()

        if st.session_state.conversation_active:
             st.success("🔴 Live - Waiting for speech...")
             
             import speech_recognition as sr
             if not pygame.mixer.get_init():
                 pygame.mixer.init()
             
             r = sr.Recognizer()
             r.dynamic_energy_threshold = True
             
             status_text = st.empty()
             
             try:
                 with sr.Microphone() as source:
                     r.adjust_for_ambient_noise(source, duration=0.5)
                     
                     while st.session_state.conversation_active:
                         status_text.write("👂 Listening...")
                         try:
                             audio = r.listen(source, timeout=None, phrase_time_limit=None)
                             wav_data = audio.get_wav_data()
                             
                             status_text.write("⏳ Processing...")
                             entry = process_pipeline(wav_data)
                             
                             if entry and entry.get("audio_resp"):
                                 status_text.write("🗣️ Speaking...")
                                 
                                 # Play audio
                                 with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
                                     fp.write(entry["audio_resp"])
                                     fp_name = fp.name
                                 
                                 pygame.mixer.music.load(fp_name)
                                 pygame.mixer.music.play()
                                 
                                 while pygame.mixer.music.get_busy():
                                     time.sleep(0.1)
                                 
                                 try:
                                    # os.unlink(fp_name) # Cleanup
                                    pass
                                 except:
                                    pass
                                 
                                 time.sleep(0.5) # Buffer
                                 
                         except sr.WaitTimeoutError:
                             continue
                             
             except Exception as e:
                 st.error(f"Error: {e}")
                 st.session_state.conversation_active = False
     
        else:
             st.info("System Standby. Click Start button or Switch Mode.")

    # Manual Upload fallback
    with st.expander("Or Upload File"):
        uploaded_file = st.file_uploader("Upload Audio", type=['wav', 'mp3', 'ogg', 'webm'])
        if uploaded_file:
            if st.button("Process Upload"):
                uploaded_file.seek(0)
                entry = process_pipeline(uploaded_file.read(), uploaded_file.name)
                if entry and entry.get("audio_resp"):
                     st.audio(entry["audio_resp"], format='audio/mp3')

# RIGHT COLUMN: CONVERSATION
with col2:
    st.subheader("Conversation")
    
    if st.session_state.voice_history:
        latest = st.session_state.voice_history[0]
        
        st.markdown(f"**You:** {latest['user_text']}")
        st.markdown(f"**EduQuill:** {latest['assistant_text']}")
        
        if latest.get("audio_resp"):
             st.audio(latest["audio_resp"], format='audio/mp3')
        
        # Performance Metrics
        with st.expander("⏱️ Performance Metrics", expanded=True):
            timings = latest.get("timing", {})
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("ASR", timings.get("ASR", "0ms"))
            m2.metric("Prosody", timings.get("Prosody", "0ms"))
            m3.metric("RAG", timings.get("RAG", "0ms"))
            m4.metric("TTS", timings.get("TTS", "0ms"))
            
            st.caption(f"Total Agent: {timings.get('Total Agent', '0ms')}")

            details = latest.get("timing_detail", {})
            if details:
                st.write("Detailed breakdown")
                st.table({"Metric": list(details.keys()), "Value": list(details.values())})

        st.divider()
        st.write("History:")
        for item in st.session_state.voice_history[1:]:
             st.text(f"You: {item['user_text'][:50]}...")
             st.text(f"AI: {item['assistant_text'][:50]}...")
             st.markdown("---")
    else:
        st.info("Start speaking to begin the conversation.")
