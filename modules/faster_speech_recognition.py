"""
Faster Speech Recognition Module - Using Faster-Whisper for 4x speed improvement
Optimized for real-time video translation with CTranslate2-accelerated inference
"""
import numpy as np

try:
    from faster_whisper import WhisperModel
    FASTER_WHISPER_AVAILABLE = True
except ImportError:
    FASTER_WHISPER_AVAILABLE = False
    print("[INFO] faster-whisper not installed. Run: pip install faster-whisper")

try:
    import webrtcvad
    VAD_AVAILABLE = True
except ImportError:
    VAD_AVAILABLE = False


class FasterSpeechRecognizer:
    """
    Optimized speech recognizer using Faster-Whisper
    4x faster than standard Whisper with same accuracy!
    """
    def __init__(self, model_size='small', language=None, device='auto'):
        """
        Initialize faster speech recognizer
        
        Args:
            model_size: Whisper model size ('tiny', 'base', 'small', 'medium', 'large')
            language: Source language code (None for auto-detect)
            device: 'cuda', 'cpu', or 'auto'
        """
        self.model_size = model_size
        self.language = language
        self.model = None
        self.sample_rate = 16000
        
        # Auto-detect best device
        if device == 'auto':
            import torch
            self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        else:
            self.device = device
        
        # Compute type based on device
        self.compute_type = "float16" if self.device == "cuda" else "int8"
        
    def load_model(self):
        """Load the Faster-Whisper model"""
        if not FASTER_WHISPER_AVAILABLE:
            print("[ERROR] faster-whisper not installed!")
            print("[ERROR] Run: pip install faster-whisper")
            return False
        
        try:
            print(f"[INFO] Loading Faster-Whisper '{self.model_size}' model...")
            print(f"[INFO] Device: {self.device}, Compute type: {self.compute_type}")
            print("[INFO] This is 4x faster than standard Whisper! ⚡")
            
            # Load model with optimizations
            self.model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
                num_workers=4  # Parallel processing
            )
            
            print(f"[OK] Faster-Whisper model loaded successfully!")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to load Faster-Whisper model: {e}")
            return False
    
    def transcribe_audio(self, audio_data):
        """
        Transcribe audio to text using Faster-Whisper
        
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
            
            # Transcribe with Faster-Whisper
            segments, info = self.model.transcribe(
                audio_data,
                language=self.language,
                task='transcribe',
                vad_filter=True,  # Built-in VAD filtering
                beam_size=5  # Balance speed and accuracy
            )
            
            # Collect all segments
            text_parts = []
            for segment in segments:
                text_parts.append(segment.text)
            
            text = " ".join(text_parts).strip()
            
            if not text:
                return None
            
            # Analyze sentence completion
            has_punctuation = any(punct in text for punct in ['.', '!', '?', '।', '。'])
            word_count = len(text.split())
            is_complete_sentence = has_punctuation or word_count >= 5
            
            return {
                'text': text,
                'language': info.language if info else 'unknown',
                'confidence': 1.0,
                'is_complete_sentence': is_complete_sentence,
                'has_punctuation': has_punctuation,
                'word_count': word_count
            }
            
        except Exception as e:
            print(f"[ERROR] Transcription failed: {e}")
            return None


class FasterRealtimeSpeechRecognizer:
    """
    Real-time speech recognition with Faster-Whisper
    Optimized for low latency video translation
    """
    def __init__(self, model_size='small', language=None):
        self.recognizer = FasterSpeechRecognizer(model_size, language)
        self.audio_buffer = []
        self.sample_rate = 16000
        
        # Voice Activity Detection
        self.vad = None
        self.use_vad = VAD_AVAILABLE
        if self.use_vad:
            self.vad = webrtcvad.Vad(2)  # Aggressiveness 0-3, 2 is balanced
            print("[OK] Voice Activity Detection enabled")
        
        # Speech detection state
        self.speech_frames = []
        self.silence_frames = 0
        self.max_silence_frames = 10  # ~0.5 seconds of silence ends speech
        self.is_speaking = False
        self.energy_threshold = 0.01
        
    def load_model(self):
        """Load the Faster-Whisper model"""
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
            
            # Check buffer size (prevent too large buffer)
            total_duration = sum(len(f) for f in self.speech_frames) / self.sample_rate
            if total_duration >= 5.0:  # Max 5 seconds
                print(f"[INFO] Buffer full ({total_duration:.1f}s), processing...")
                result = self._process_speech_buffer()
                return result
                
        else:
            # No speech detected
            if self.is_speaking:
                self.silence_frames += 1
                self.speech_frames.append(audio_chunk)
                
                # End of speech detected
                if self.silence_frames >= self.max_silence_frames:
                    print("[VAD] Speech ended")
                    result = self._process_speech_buffer()
                    return result
        
        return None
    
    def _is_speech(self, audio_chunk):
        """Detect if audio chunk contains speech"""
        if self.use_vad and self.vad:
            try:
                # Convert to int16 for VAD
                audio_int16 = (audio_chunk * 32767).astype(np.int16)
                frame_length = 480
                
                if len(audio_int16) < frame_length:
                    audio_int16 = np.pad(audio_int16, (0, frame_length - len(audio_int16)))
                
                frame = audio_int16[:frame_length].tobytes()
                return self.vad.is_speech(frame, self.sample_rate)
            except:
                return self._energy_based_detection(audio_chunk)
        else:
            return self._energy_based_detection(audio_chunk)
    
    def _energy_based_detection(self, audio_chunk):
        """Simple energy-based speech detection (fallback)"""
        energy = np.sqrt(np.mean(audio_chunk ** 2))
        return energy > self.energy_threshold
    
    def _process_speech_buffer(self):
        """Process accumulated speech frames"""
        if not self.speech_frames:
            return None
        
        try:
            # Concatenate all speech frames
            audio_data = np.concatenate(self.speech_frames)
            duration = len(audio_data) / self.sample_rate
            
            print(f"[STT] Processing {duration:.1f}s of speech")
            
            # Skip very short audio
            if duration < 0.3:
                print("[INFO] Audio too short, skipping")
                self.clear_buffer()
                return None
            
            # Transcribe with Faster-Whisper (super fast!)
            result = self.recognizer.transcribe_audio(audio_data)
            
            # Clear buffer
            self.clear_buffer()
            
            return result
            
        except Exception as e:
            print(f"[ERROR] Speech buffer processing failed: {e}")
            self.clear_buffer()
            return None
    
    def clear_buffer(self):
        """Clear the audio buffer and reset speech detection state"""
        self.audio_buffer = []
        self.speech_frames = []
        self.silence_frames = 0
        self.is_speaking = False
