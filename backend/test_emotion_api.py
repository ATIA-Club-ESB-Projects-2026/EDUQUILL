import requests
import numpy as np
import soundfile as sf
import io

def create_dummy_audio():
    # Generate 1 second of silence/tone
    sr = 16000
    t = np.linspace(0, 1, sr)
    # 440Hz tone
    audio = 0.5 * np.sin(2 * np.pi * 440 * t)
    
    # Save to bytes
    buffer = io.BytesIO()
    sf.write(buffer, audio, sr, format='WAV')
    buffer.seek(0)
    return buffer

def test_emotion_api():
    url = "http://127.0.0.1:8000/api/v1/voice/process"
    
    print(f"Testing API: {url}")
    audio_file = create_dummy_audio()
    
    files = {"file": ("test.wav", audio_file, "audio/wav")}
    data = {
        "session_id": "test_script",
        "enable_emotion": "true",
        "enable_prosody": "false"
    }
    
    try:
        response = requests.post(url, files=files, data=data)
        if response.status_code == 200:
            result = response.json()
            emotion = result.get("paralinguistics", {}).get("emotion")
            print("\n✅ API Response Success")
            print(f"Detected Text: '{result.get('text')}'")
            if emotion:
                print(f"🎭 Detected Emotion: {emotion.get('primary')} (Confidence: {emotion.get('confidence'):.2f})")
                print(f"   All Scores: {emotion.get('all_scores')}")
            else:
                print("❌ Emotion field missing or None.")
        else:
            print(f"❌ API Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"❌ Connection Error: {e}")
        print("Make sure the backend server is running!")

if __name__ == "__main__":
    test_emotion_api()
