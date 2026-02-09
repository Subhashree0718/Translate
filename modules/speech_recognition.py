"""
Speech Recognition Module - Convert audio to text using Whisper
Enhanced with Voice Activity Detection (VAD) for better performance
"""
import whisper
import numpy as np
import torch
import struct
try:
    import webrtcvad
    VAD_AVAILABLE = True
except ImportError:
    VAD_AVAILABLE = False
    print("[WARN] webrtcvad not available, VAD disabled")


class SpeechRecognizer:
    def __init__(self, model_size='tiny', language=None):
        """
        Initialize speech recognizer with Whisper
        
        Args:
            model_size: Whisper model size ('tiny', 'base', 'small', 'medium', 'large')
                       tiny: fastest, least accurate (~75MB)
                       base: good balance (~150MB)
                       small: better accuracy (~500MB)
            language: Source language code (None for auto-detect)
        """
        self.model_size = model_size
        self.language = language
        self.model = None
        self.sample_rate = 16000  # Whisper expects 16kHz
        
    def load_model(self):
        """Load the Whisper model"""
        try:
            print(f"[INFO] Loading Whisper model '{self.model_size}'...")
            print("[INFO] This may take a minute for first-time download...")
            
            # Check if CUDA is available
            device = "cuda" if torch.cuda.is_available() else "cpu"
            print(f"[INFO] Using device: {device}")
            
            self.model = whisper.load_model(self.model_size, device=device)
            print(f"[OK] Whisper model loaded successfully")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to load Whisper model: {e}")
            return False
    
    def transcribe_audio(self, audio_data):
        """
        Transcribe audio to text
        
        Args:
            audio_data: numpy array of audio samples (16kHz)
            
        Returns:
            dict with 'text' and 'language' keys, or None on error
        """
        if self.model is None:
            print("[ERROR] Model not loaded. Call load_model() first")
            return None
        
        try:
            # Ensure audio is the right format
            if isinstance(audio_data, list):
                audio_data = np.array(audio_data)
            
            # Convert to float32 and normalize
            audio_data = audio_data.astype(np.float32)
            
            # Whisper expects audio in range [-1, 1]
            if audio_data.max() > 1.0 or audio_data.min() < -1.0:
                audio_data = audio_data / np.abs(audio_data).max()
            
            # Transcribe
            options = {
                'language': self.language,
                'task': 'transcribe',
                'fp16': False  # Use fp32 for CPU
            }
            
            result = self.model.transcribe(audio_data, **options)
            
            text = result['text'].strip()
            language = result.get('language', 'unknown')
            
            # Analyze sentence completion
            has_punctuation = any(punct in text for punct in ['.', '!', '?', '।', '。'])
            
            # Simple heuristic: consider it complete if it has punctuation or is reasonably long
            word_count = len(text.split())
            is_complete_sentence = has_punctuation or word_count >= 5
            
            return {
                'text': text,
                'language': language,
                'confidence': 1.0,  # Whisper doesn't provide word-level confidence
                'is_complete_sentence': is_complete_sentence,
                'has_punctuation': has_punctuation,
                'word_count': word_count
            }
            
        except Exception as e:
            print(f"[ERROR] Transcription failed: {e}")
            return None
    
    def transcribe_audio_stream(self, audio_chunks, min_duration=2.0):
        """
        Transcribe from continuous audio stream
        Accumulates chunks until minimum duration is reached
        
        Args:
            audio_chunks: List of numpy arrays
            min_duration: Minimum audio duration in seconds before transcribing
            
        Returns:
            Transcription result or None if not enough audio yet
        """
        # Concatenate all chunks
        if not audio_chunks:
            return None
        
        audio_data = np.concatenate(audio_chunks)
        
        # Check if we have enough audio
        duration = len(audio_data) / self.sample_rate
        if duration < min_duration:
            return None
        
        # Transcribe
        return self.transcribe_audio(audio_data)


class RealtimeSpeechRecognizer:
    """
    Real-time speech recognition with buffer management and VAD
    Optimized for low latency with Voice Activity Detection
    """
    def __init__(self, model_size='tiny', language=None):
        self.recognizer = SpeechRecognizer(model_size, language)
        self.audio_buffer = []
        self.buffer_duration = 0
        self.min_buffer_duration = 1.0  # Minimum speech duration before processing
        self.max_buffer_duration = 5.0  # Maximum buffer to prevent memory issues
        self.sample_rate = 16000
        
        # Voice Activity Detection
        self.vad = None
        self.use_vad = VAD_AVAILABLE
        if self.use_vad:
            self.vad = webrtcvad.Vad(2)  # Aggressiveness 0-3, 2 is balanced
            print("[OK] Voice Activity Detection enabled")
        else:
            print("[INFO] VAD not available, using energy-based detection")
        
        # Speech detection state
        self.speech_frames = []
        self.silence_frames = 0
        self.max_silence_frames = 10  # ~0.5 seconds of silence ends speech
        self.is_speaking = False
        
        # Energy-based detection (fallback)
        self.energy_threshold = 0.01  # Adjust based on testing
        
    def load_model(self):
        """Load the Whisper model"""
        return self.recognizer.load_model()
    
    def add_audio(self, audio_chunk):
        """
        Add audio chunk to buffer with Voice Activity Detection
        
        Args:
            audio_chunk: numpy array of audio samples
            
        Returns:
            Transcription result if speech is complete, None otherwise
        """
        # Flatten the audio chunk if it's 2D (stereo)
        if audio_chunk.ndim > 1:
            audio_chunk = audio_chunk.flatten()
        
        # Detect if this chunk contains speech
        is_speech = self._is_speech(audio_chunk)
        
        if is_speech:
            # Speech detected
            self.speech_frames.append(audio_chunk)
            self.silence_frames = 0
            
            if not self.is_speaking:
                self.is_speaking = True
                print("[VAD] Speech started")
            
            # Check buffer size
            total_duration = sum(len(f) for f in self.speech_frames) / self.sample_rate
            
            # Prevent buffer from getting too large
            if total_duration >= self.max_buffer_duration:
                print(f"[INFO] Buffer full ({total_duration:.1f}s), processing...")
                result = self._process_speech_buffer()
                return result
                
        else:
            # No speech detected
            if self.is_speaking:
                self.silence_frames += 1
                self.speech_frames.append(audio_chunk)  # Keep silence between words
                
                # End of speech detected
                if self.silence_frames >= self.max_silence_frames:
                    print("[VAD] Speech ended")
                    result = self._process_speech_buffer()
                    return result
        
        return None
    
    def _is_speech(self, audio_chunk):
        """
        Detect if audio chunk contains speech
        
        Args:
            audio_chunk: numpy array of audio samples
            
        Returns:
            bool: True if speech detected
        """
        if self.use_vad and self.vad:
            try:
                # WebRTC VAD requires 16-bit PCM at specific lengths
                # Convert float32 [-1, 1] to int16
                audio_int16 = (audio_chunk * 32767).astype(np.int16)
                
                # VAD works with frames of 10, 20, or 30ms
                # For 16kHz, 30ms = 480 samples
                frame_length = 480
                
                # Take first frame_length samples
                if len(audio_int16) < frame_length:
                    # Pad with zeros if too short
                    audio_int16 = np.pad(audio_int16, (0, frame_length - len(audio_int16)))
                
                frame = audio_int16[:frame_length].tobytes()
                
                # Check if frame contains speech
                return self.vad.is_speech(frame, self.sample_rate)
                
            except Exception as e:
                # Fallback to energy-based detection
                return self._energy_based_detection(audio_chunk)
        else:
            # Use energy-based detection
            return self._energy_based_detection(audio_chunk)
    
    def _energy_based_detection(self, audio_chunk):
        """
        Simple energy-based speech detection (fallback)
        
        Args:
            audio_chunk: numpy array of audio samples
            
        Returns:
            bool: True if energy exceeds threshold
        """
        energy = np.sqrt(np.mean(audio_chunk ** 2))
        return energy > self.energy_threshold
    
    def _process_speech_buffer(self):
        """
        Process accumulated speech frames
        
        Returns:
            Transcription result or None
        """
        if not self.speech_frames:
            return None
        
        try:
            # Concatenate all speech frames
            audio_data = np.concatenate(self.speech_frames)
            duration = len(audio_data) / self.sample_rate
            
            print(f"[STT] Processing {duration:.1f}s of speech")
            
            # Only transcribe if we have meaningful audio
            if duration < 0.3:  # Less than 300ms is likely noise
                print("[INFO] Audio too short, skipping")
                self.clear_buffer()
                return None
            
            # Transcribe
            result = self.recognizer.transcribe_audio(audio_data)
            
            # Clear buffer
            self.clear_buffer()
            
            return result
            
        except Exception as e:
            print(f"[ERROR] Speech buffer processing failed: {e}")
            self.clear_buffer()
            return None
    
    def _transcribe_buffer(self):
        """Transcribe the current buffer"""
        if not self.audio_buffer:
            return None
        
        try:
            # Concatenate all chunks
            audio_data = np.concatenate(self.audio_buffer)
            
            # Limit audio length to prevent memory issues
            max_samples = self.sample_rate * self.max_buffer_duration
            if len(audio_data) > max_samples:
                print(f"[WARN] Audio too long ({len(audio_data)} samples), trimming to {max_samples}")
                audio_data = audio_data[-max_samples:]  # Keep most recent
            
            # Transcribe
            return self.recognizer.transcribe_audio(audio_data)
        
        except Exception as e:
            print(f"[ERROR] Buffer transcription failed: {e}")
            return None
    
    def clear_buffer(self):
        """Clear the audio buffer and reset speech detection state"""
        self.audio_buffer = []
        self.buffer_duration = 0
        self.speech_frames = []
        self.silence_frames = 0
        self.is_speaking = False
