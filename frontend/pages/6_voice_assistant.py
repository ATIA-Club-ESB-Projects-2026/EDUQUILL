"""
Voice Assistant Page.

This page provides voice-based interaction with the AI assistant.
"""

import streamlit as st
import requests
import io
import json
import base64
import time
import os
import tempfile
import struct
import math
from streamlit_mic_recorder import mic_recorder

# Constants
API_URL = "http://127.0.0.1:8000/api/v1"

st.set_page_config(page_title="Voice Assistant", page_icon="🎤")

st.title("🎤 Voice Assistant")

# --- Sidebar Settings ---
with st.sidebar:
    st.header("Settings")
    mode = st.radio("Mode", ["Browser (Standard)", "Local (Hands-Free)"], index=0)
    
    st.info("""
    **Browser Mode**: Works everywhere. Manual start/stop.
    **Local Mode**: Uses server microphone. Auto-start & Barge-in enabled.
    """)
    
    if mode == "Local (Hands-Free)":
        st.warning("⚠️ For Barge-In: Use HEADPHONES to avoid the AI hearing itself (Echo)!")
    
    st.divider()
    st.subheader("Text-to-Speech Settings")
    
    # Initialize TTS settings if not already set
    if "tts_provider" not in st.session_state:
        st.session_state.tts_provider = "ElevenLabs (Premium)"
    if "elevenlabs_voice" not in st.session_state:
        st.session_state.elevenlabs_voice = "Elli"
    
    # TTS Provider Selection
    current_provider_index = 0 if st.session_state.get("tts_provider", "ElevenLabs (Premium)") == "ElevenLabs (Premium)" else 1
    tts_provider = st.radio(
        "TTS Provider",
        ["ElevenLabs (Premium)", "gTTS (Basic)"],
        index=current_provider_index,
        help="ElevenLabs: High-quality voices, requires API key. gTTS: Free but basic quality.",
        key="tts_provider_radio"
    )
    st.session_state.tts_provider = tts_provider
    
    # Voice selection for ElevenLabs
    if tts_provider == "ElevenLabs (Premium)":
        voice_options = ["Elli", "Rachel", "Adam", "Antoni", "Bella", "Josh", "Arnold", "Sam"]
        current_voice = st.session_state.get("elevenlabs_voice", "Elli")
        current_index = voice_options.index(current_voice) if current_voice in voice_options else 0
        elevenlabs_voice = st.selectbox(
            "Voice",
            voice_options,
            index=current_index,
            help="Select an ElevenLabs voice",
            key="elevenlabs_voice_select"
        )
        st.session_state.elevenlabs_voice = elevenlabs_voice
    else:
        elevenlabs_voice = "Elli"  # Default, won't be used for gTTS
        st.session_state.elevenlabs_voice = elevenlabs_voice

# Session State Initialization
if "voice_history" not in st.session_state:
    st.session_state.voice_history = []
if "processing" not in st.session_state:
    st.session_state.processing = False
if "conversation_active" not in st.session_state:
    st.session_state.conversation_active = False

# Auto-start logic for Local Mode
if mode == "Local (Hands-Free)" and not st.session_state.conversation_active:
    st.session_state.conversation_active = True

def autoplay_audio_browser(audio_bytes):
    """Browser-based playback (Standard Mode)"""
    b64 = base64.b64encode(audio_bytes).decode()
    md = f"""
        <audio controls autoplay>
        <source src="data:audio/mp3;base64,{b64}" type="audio/mp3">
        </audio>
    """
    st.markdown(md, unsafe_allow_html=True)

def process_pipeline(audio_bytes, filename="recording.wav"):
    """
    Full pipeline: Audio -> ASR -> Chat -> TTS
    """
    st.session_state.processing = True
    
    try:
        # 1. PROCESS VOICE (ASR + Paralinguistics)
        with st.status("Processing Audio...", expanded=True) as status:
            status.write("👂 Transcribing audio...")
            files = {"file": (filename, audio_bytes, "audio/wav")}
            data = {
                "session_id": "streamlit_user", 
                "enable_emotion": "true",
                "enable_prosody": "true"
            }
            
            response = requests.post(f"{API_URL}/voice/process", files=files, data=data)
            if response.status_code != 200:
                status.update(label="Error in audio processing", state="error")
                st.error(f"ASR Error: {response.text}")
                return None

            voice_data = response.json()
            user_text = voice_data.get("text", "")
            
            # Display metrics immediately
            status.write(f"📝 Text: \"{user_text}\"")
            if not user_text:
                status.update(label="No speech detected", state="warning")
                return None

            # Get Emotion
            emotion_data = voice_data.get("paralinguistics", {}).get("emotion")
            # Use 'label' instead of 'primary' to match schema
            detected_emotion = emotion_data.get("label") if emotion_data else None
            emotion_confidence = emotion_data.get("confidence", 0.0) if emotion_data else 0.0
            
            if detected_emotion and detected_emotion != "None" and not detected_emotion.startswith("Error"):
                # Show inside status
                status.write(f"🎭 Emotion: **{detected_emotion}** ({int(emotion_confidence*100)}%)")
                # Also save to session state for persistent display if needed
                st.session_state.last_emotion = f"{detected_emotion} ({int(emotion_confidence*100)}%)"
            else:
                status.write("⚠️ Emotion: None or not detected")

            # 2. CHAT RESPONSE (RAG)
            status.write("🧠 Thinking...")
            chat_payload = {
                "query": user_text,
                "session_id": "streamlit_user",
                "k": 3,
                "include_sources": False,
                "emotion": detected_emotion
            }
            
            chat_response = requests.post(f"{API_URL}/chat/query", json=chat_payload)
            if chat_response.status_code != 200:
                status.update(label="Error in chat generation", state="error")
                st.error(f"Chat Error: {chat_response.text}")
                return None
            
            chat_data = chat_response.json()
            answer_text = chat_data.get("answer", "I couldn't generate an answer.")
            status.write("💡 Answer generated.")

            # 3. TEXT TO SPEECH (TTS)
            status.write("🗣️ Synthesizing speech...")
            # Determine provider from session state
            provider = "elevenlabs" if st.session_state.tts_provider == "ElevenLabs (Premium)" else "gtts"
            tts_payload = {
                "text": answer_text, 
                "language": "en",
                "provider": provider,
                "voice": st.session_state.elevenlabs_voice if provider == "elevenlabs" else "Elli"
            }
            tts_response = requests.post(f"{API_URL}/voice/synthesize", json=tts_payload)
            
            if tts_response.status_code != 200:
                status.update(label="Error in TTS", state="error")
                st.error(f"TTS Error: {tts_response.text}")
                return None
            
            audio_response = tts_response.content
            status.update(label="Done!", state="complete", expanded=False)
            
            # Save to history
            entry = {
                "user_text": user_text,
                "assistant_text": answer_text,
                "metrics": voice_data.get("paralinguistics", {}),
                "audio_resp": audio_response
            }
            st.session_state.voice_history.insert(0, entry)
            
            return entry

    except Exception as e:
        st.error(f"Pipeline error: {e}")
        return None
    finally:
        st.session_state.processing = False

# --- UI Layout ---

col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("Input")
    
    if mode == "Browser (Standard)":
        st.write("Click microphone to start/stop recording.")

        # Mic recorder
        audio_data = mic_recorder(
            start_prompt="🎙️ Start Recording",
            stop_prompt="🛑 Stop Recording",
            key='recorder_main'
        )

        # Trigger processing if new audio
        if audio_data:
            last_audio = st.session_state.get("last_audio_bytes")
            current_audio = audio_data['bytes']
            
            if last_audio != current_audio:
                st.session_state.last_audio_bytes = current_audio
                entry = process_pipeline(current_audio)
                if entry and entry.get("audio_resp"):
                    autoplay_audio_browser(entry["audio_resp"])

    else: # Local Mode (Barge-in Enabled)
        st.write("Hands-Free Continuous Mode (Barge-In Enabled)")
        
        with st.expander("Advanced Output Settings"):
            dynamic_threshold = st.checkbox("Dynamic Energy Threshold", value=True)
            energy_threshold = st.slider("Energy Threshold (Sensitivity)", 100, 4000, 300, help="Lower = more sensitive.")
            pause_threshold = st.slider("Pause Threshold", 0.5, 5.0, 2.0, help="Seconds of silence to trigger stop.")

        stop_btn = st.button("Stop Conversation")
        if stop_btn:
            st.session_state.conversation_active = False
            st.rerun()

        if st.session_state.conversation_active:
             st.success("🔴 Live - Waiting for speech...")
             
             import speech_recognition as sr
             import pygame
             
             # Init Audio
             if not pygame.mixer.get_init():
                 pygame.mixer.init()
             
             r = sr.Recognizer()
             r.pause_threshold = pause_threshold
             r.dynamic_energy_threshold = dynamic_threshold
             
             status_text = st.empty()
             
             try:
                 with sr.Microphone() as source:
                     # 1. ADJUST FOR NOISE
                     if dynamic_threshold:
                         status_text.info("Adjusting for noise...")
                         r.adjust_for_ambient_noise(source, duration=0.5)
                     else:
                         r.energy_threshold = energy_threshold

                     # Loop Handler
                     # We use a placeholder for "Next Audio" if barge-in happened
                     next_audio_input = None
                     
                     while st.session_state.conversation_active:
                         
                         # A. LISTEN (if no barge-in capture)
                         if not next_audio_input:
                             status_text.write("👂 Listening...")
                             try:
                                 audio = r.listen(source, timeout=None, phrase_time_limit=None)
                                 wav_data = audio.get_wav_data()
                             except sr.WaitTimeoutError:
                                 continue
                         else:
                             status_text.write("👂 Processing interruption...")
                             wav_data = next_audio_input.get_wav_data()
                             next_audio_input = None
                         
                         # B. PROCESS
                         status_text.write("⏳ Processing...")
                         entry = process_pipeline(wav_data)
                         
                         if not entry or not entry.get("audio_resp"):
                             # Silent retry on noise/silence
                             status_text.write("👂 Listening...") 
                             continue 
                             
                         # C. SPEAK with BARGE-IN
                         status_text.write("🗣️ Speaking (You can interrupt)...")
                         
                         # Save MP3 to temp
                         with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
                             fp.write(entry["audio_resp"])
                             fp_name = fp.name
                         
                         pygame.mixer.music.load(fp_name)
                         pygame.mixer.music.play()
                         
                         # Manual Barge-in Loop using Energy Detection
                         interrupted = False
                         chunk_size = 1024 
                         frames = []
                         
                         # Thresholds
                         current_env_energy = r.energy_threshold
                         interrupt_threshold = max(current_env_energy, 900) * 1.1 
                         silence_threshold = current_env_energy * 0.8
                         
                         # State
                         silence_frames = 0
                         max_silence_frames = int(2.0 * (source.SAMPLE_RATE / chunk_size)) 
                         
                         # Visual Debug
                         energy_metric = st.empty()
                         status_text.write(f"🔊 Monitoring Energy... (Thresh: {int(interrupt_threshold)})")
                         
                         while pygame.mixer.music.get_busy():
                             try:
                                 buffer = source.stream.read(chunk_size)
                                 
                                 # RMS Calculation
                                 count = len(buffer) // 2
                                 shorts = struct.unpack(str(count) + 'h', buffer)
                                 sum_squares = sum(s * s for s in shorts)
                                 rms = math.sqrt(sum_squares / count)
                                 
                                 # Debug feedback
                                 energy_metric.info(f"Energy: {int(rms)} / {int(interrupt_threshold)}")
                                 
                                 if rms > interrupt_threshold:
                                     status_text.warning(f"🛑 Interrupted! (Energy: {int(rms)})")
                                     pygame.mixer.music.stop()
                                     interrupted = True
                                     frames.append(buffer) # Start capturing
                                     break
                                 
                             except Exception as e:
                                 status_text.error(f"Stream Error: {e}")
                                 pass
                             
                         
                         # If Interrupted: Continue Capturing (Manual VAD)
                         if interrupted:
                             status_text.write("👂 Listening to command...")
                             energy_metric.empty()
                             
                             while True:
                                 try:
                                     buffer = source.stream.read(chunk_size)
                                     frames.append(buffer)
                                     
                                     count = len(buffer) // 2
                                     shorts = struct.unpack(str(count) + 'h', buffer)
                                     sum_squares = sum(s * s for s in shorts)
                                     rms = math.sqrt(sum_squares / count)
                                     
                                     if rms > silence_threshold:
                                         silence_frames = 0 
                                     else:
                                         silence_frames += 1
                                         
                                     if silence_frames > max_silence_frames:
                                         break 
                                 except:
                                     break
                                     
                             raw_data = b"".join(frames)
                             wav_data = sr.AudioData(raw_data, source.SAMPLE_RATE, source.SAMPLE_WIDTH).get_wav_data()
                             
                             class AudioMock:
                                 def __init__(self, data): self.data = data
                                 def get_wav_data(self): return self.data
                                 
                             next_audio_input = AudioMock(wav_data)
                             
                         else:
                             # Finished naturally
                             next_audio_input = None
                             time.sleep(0.5) # Post-playback buffer
                         
                         try:
                            # os.unlink(fp_name)
                            pass
                         except:
                            pass

             except Exception as e:
                 st.error(f"Error: {e}")
                 st.session_state.conversation_active = False # Stop on error
     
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

with col2:
    st.subheader("Conversation")
    
    if st.session_state.voice_history:
        latest = st.session_state.voice_history[0]
        
        st.markdown(f"**You:** {latest['user_text']}")
        st.markdown(f"**EduQuill:** {latest['assistant_text']}")
        
        # Play button for latest again
        if latest.get("audio_resp"):
             st.audio(latest["audio_resp"], format='audio/mp3')
        
        # Metrics
        st.caption("Thinking Process & Metrics:")
        metrics = latest.get('metrics', {})
        emotion_data = metrics.get("emotion")
        if isinstance(emotion_data, dict):
            # Use 'label' instead of 'primary' to match schema
            emotion_label = emotion_data.get('label', 'Unknown')
            conf = emotion_data.get('confidence', 0.0)
            
            # Only show if we have a valid emotion label
            if emotion_label and emotion_label != "None" and not str(emotion_label).startswith("Error"):
                st.metric("Detected Emotion", f"{str(emotion_label).title()} ({int(conf*100)}%)")
            else:
                st.metric("Detected Emotion", f"Unknown ({int(conf*100)}%)")
                
        elif emotion_data:
            st.metric("Detected Emotion", str(emotion_data))
        
        with st.expander("Full Metadata"):
             st.json(metrics)
        
        st.divider()
        st.write("History:")
        for item in st.session_state.voice_history[1:]:
             st.text(f"You: {item['user_text'][:50]}...")
             st.text(f"AI: {item['assistant_text'][:50]}...")
             st.markdown("---")
    else:
        st.info("Start speaking to begin the conversation.")
