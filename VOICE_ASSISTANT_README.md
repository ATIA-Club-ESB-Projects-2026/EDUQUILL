# 🎤 EduQuill Voice Assistant

The **EduQuill Voice Assistant** is a real-time conversational interface for the EduQuill platform. It combines speech recognition, intent analysis, RAG (Retrieval-Augmented Generation), and text-to-speech to verify user study materials via voice.

## ✨ Features

- **Dual Modes**: 
  - **Browser Mode**: Generic/safe mode. Works in any browser (Chrome, Edge, etc.). Push-to-talk interaction.
  - **Local (Hands-Free) Mode**: Runs on the server machine. Supports continuous conversation with "barge-in" (interruption) capabilities.
- **Emotion Detection**: analyzes the user's voice tone (e.g., Happy, Sad, Afraid) using Whisper-based models to adapt the AI's response.
- **Speech-to-Text (ASR)**: Powered by `faster-whisper` (int8 quantized) for low-latency transcription.
- **Text-to-Speech (TTS)**: 
  - **ElevenLabs**: High-quality, emotive voices (Requires API Key).
  - **gTTS**: Basic, free fallback.
- **Performance Metrics**: Real-time display of execution times for ASR, Emotion, and TTS processing.

## 🚀 Setup

### Prerequisites
1.  **Python 3.10+**
2.  **Microphone** (for Local Mode on the server).
3.  **FFmpeg** installed and added to PATH (required for audio processing).

### Dependencies
Ensure you have the required packages installed:
```bash
pip install -r requirements.txt
```
*Key libraries: `streamlit`, `faster-whisper`, `transformers`, `torch`, `SpeechRecognition`, `pygame`, `elevenlabs`.*

### Environment Variables
For premium voices, set your ElevenLabs API key in `.env`:
```env
ELEVENLABS_API_KEY=your_api_key_here
```

## 📖 Usage

1.  **Start the Backend**:
    ```bash
    uvicorn backend.main:app --reload
    ```
2.  **Start the Frontend**:
    ```bash
    streamlit run frontend/app.py
    ```
3.  **Navigate to "Voice Assistant"**:
    - Select **Browser Mode** for standard push-to-talk.
    - Select **Local Mode** if running locally and you want hands-free conversation. **Headphones are required** for Local Mode to prevent echo.

## ⚙️ Configuration

- **Settings Page**: verify "Enable Emotion Detection" is ON.
- **Voice Assistant Sidebar**:
    - **Mode**: Switch between Browser and Local.
    - **TTS Provider**: Choose between ElevenLabs (Premium) or gTTS (Free).
    - **Voice**: Select your preferred AI voice persona (e.g., Elli, Rachel).

## 🔧 Troubleshooting

- **"ModuleNotFoundError: No module named 'frontend'"**:
  - The application includes a fix to auto-detect the project root. Ensure you run the app from the project root directory.
- **Audio Echoing**:
  - In *Local Mode*, if the AI hears itself, it will interrupt itself. Use headphones.
- **Emotion Detection Errors**:
  - On first run, the emotion model (`whisper-large-v3` variant) will download. This may take a few minutes. If it fails, check your internet connection.

## 📊 Performance Notes

The UI displays timing metrics for debug purposes:
- **ASR**: ~200-500ms (CPU dependent)
- **Emotion**: ~500-1000ms
- **TTS**: ~1-2s (Network dependent for ElevenLabs)
