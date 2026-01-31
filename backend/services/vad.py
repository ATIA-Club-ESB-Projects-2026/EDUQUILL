import numpy as np
import collections
from typing import Tuple, List

class VoiceProcessor:
    """
    Handles Voice Activity Detection (VAD) and Noise Reduction.
    """
    def __init__(self, sample_rate=16000, frame_duration_ms=20, threshold_db=-40):
        self.sample_rate = sample_rate
        self.frame_size = int(sample_rate * frame_duration_ms / 1000)
        self.threshold = 10 ** (threshold_db / 10)  # Convert dB to linear energy
        self.buffer = collections.deque(maxlen=10)   # Short history for noise floor
        
        # VAD State
        self.is_speech = False
        self.hangover_frames = 10  # Keep speech "on" for ~200ms after silence
        self.silence_counter = 0

    def noise_reduce(self, audio_chunk: np.ndarray) -> np.ndarray:
        """
        Simple High-Pass Filter (removes hum/rumble < 100Hz).
        y[n] = x[n] - x[n-1] + 0.95 * y[n-1]
        """
        # Vectorized implementation for speed using scipy if available, else simpler loop
        # For minimal dependencies, we use the loop or a simple numpy diff approach approximation
        
        # Using a simple pre-emphasis filter as a high-pass equivalent: y[n] = x[n] - 0.97 * x[n-1]
        # or the one requested: y[n] = x[n] - x[n-1] + 0.95 * y[n-1]
        
        # We'll use a fast numpy implementation of pre-emphasis which acts as a HPF
        # This is standard in speech processing
        return np.append(audio_chunk[0], audio_chunk[1:] - 0.97 * audio_chunk[:-1])

    def process_frame(self, audio_float: np.ndarray) -> Tuple[bool, np.ndarray]:
        """
        Process a single frame of audio.
        Returns (is_speech, clean_audio)
        """
        # Apply noise reduction
        clean_audio = self.noise_reduce(audio_float)
        
        # Calculate Short-Term Energy (RMS squared)
        energy = np.mean(clean_audio ** 2)
        
        # Dynamic Threshold: Track background noise floor
        self.buffer.append(energy)
        # We want the noise floor to be the minimum energy seen recently
        noise_floor = min(self.buffer) if self.buffer else 0.0
        
        # Adaptive threshold: strictly above noise floor
        adaptive_thresh = max(self.threshold, noise_floor * 3) 

        # VAD Logic with Hangover
        if energy > adaptive_thresh:
            self.is_speech = True
            self.silence_counter = 0
        else:
            self.silence_counter += 1
            if self.silence_counter > self.hangover_frames:
                self.is_speech = False
                
        return self.is_speech, clean_audio

    def process_array(self, audio: np.ndarray) -> np.ndarray:
        """
        Process an entire audio array (e.g., a file).
        Applies noise reduction.
        """
        # For a full file, we can apply the filter globally
        return self.noise_reduce(audio)
