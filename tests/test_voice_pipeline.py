
import sys
import os
import unittest
from unittest.mock import MagicMock, patch
import numpy as np

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

class TestVoicePipeline(unittest.TestCase):

    def setUp(self):
        # We patch the class where it is imported in the module, or where it is defined
        # Since faster_whisper is imported at top level, we assume it's installed. 
        # We need to mock the INSTANCE creation.
        pass

    @patch('backend.services.audio_pipeline.WhisperModel')
    def test_pipeline_execution(self, MockWhisper):
        # Setup Mock ASR
        mock_asr_instance = MockWhisper.return_value
        
        Segment = MagicMock()
        Segment.start = 0.0
        Segment.end = 1.0
        Segment.text = "Hello world"
        Segment.avg_logprob = -0.1
        
        Info = MagicMock()
        Info.language = "en"
        
        mock_asr_instance.transcribe.return_value = ([Segment], Info)
        
        # Import pipeline
        from backend.services.audio_pipeline import AudioPipeline, AudioConfig
        from backend.schemas.voice import VoiceProcessResponse
        
        pipeline = AudioPipeline()
        # Force inject mock model to avoid loading
        pipeline.asr_model = mock_asr_instance
        
        # Mock emotion extraction to test orchestration first
        with patch.object(pipeline, '_extract_emotion', return_value={
            "label": "happy", 
            "confidence": 0.95, 
            "valence": None, 
            "arousal": None
        }) as mock_emotion:
            
            # Mock prosody
            with patch.object(pipeline, '_extract_prosody', return_value={
                "speech_rate_wps": 0.0,
                "pitch_mean_hz": 440.0,
                "pitch_range_hz": 100.0,
                "energy_db": -10.0,
                "pause_ratio": 0.1
            }) as mock_prosody:
                
                cfg = AudioConfig(enable_emotion=True, enable_prosody=True)
                audio_data = np.zeros(16000, dtype=np.float32)
                
                # Run Pipeline
                result = pipeline.build_user_state(audio_data, 16000, "test_session", cfg)
                
                print("\n[TEST] Pipeline Output:", result)
                
                # Verify Schema
                try:
                    VoiceProcessResponse(**result)
                    print("[TEST] Schema Validation: PASSED")
                except Exception as e:
                    self.fail(f"Schema Validation FAILED: {e}")
                
                self.assertEqual(result['text'], "Hello world")
                self.assertEqual(result['paralinguistics']['emotion']['label'], "happy")

if __name__ == '__main__':
    unittest.main()
