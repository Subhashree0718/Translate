"""
Video Translation Service - Coordinates audio capture, speech recognition, and caption display
"""
from PyQt5.QtCore import QObject, QThread, pyqtSignal
from modules.audio_capture import AudioCapture
from modules.speech_recognition import RealtimeSpeechRecognizer


class VideoTranslationService(QObject):
    # Signals
    caption_ready = pyqtSignal(str, str)  # (original_text, translated_text)
    error_occurred = pyqtSignal(str)
    audio_level = pyqtSignal(float, float)  # (current_level, peak_level)
    
    def __init__(self, translator, target_language='ta'):
        super().__init__()
        self.translator = translator
        self.target_language = target_language
        self.is_active = False
        
        # Components
        self.audio_capture = None
        self.speech_recognizer = None
        self.worker_thread = None
        
        # Context tracking for better translations
        self.recent_translations = []
        self.max_context_items = 3
        
        # Audio monitoring
        self.monitor_timer = None
        
    def start(self):
        """Start video translation service"""
        if self.is_active:
            print("[WARN] Video translation already active")
            return False
        
        try:
            print("[INFO] Starting video translation service...")
            
            # Initialize audio capture
            self.audio_capture = AudioCapture(sample_rate=16000, channels=1)
            
            # Get Whisper model size from settings (default: base for real-time speed)
            from modules.settings_manager import SettingsManager
            settings = SettingsManager()
            model_size = settings.get('whisper_model_size', 'base')
            
            # Try to use Faster-Whisper first (4x faster!)
            try:
                from modules.faster_speech_recognition import FasterRealtimeSpeechRecognizer, FASTER_WHISPER_AVAILABLE
                
                if FASTER_WHISPER_AVAILABLE:
                    print(f"[INFO] Using Faster-Whisper '{model_size}' model (4x faster!) ⚡")
                    self.speech_recognizer = FasterRealtimeSpeechRecognizer(
                        model_size=model_size,
                        language=None  # Auto-detect
                    )
                else:
                    raise ImportError("Faster-Whisper not available")
                    
            except ImportError:
                print(f"[INFO] Faster-Whisper not available, using standard Whisper '{model_size}' model")
                print("[INFO] Install faster-whisper for 4x speed: pip install faster-whisper")
                
                # Fallback to regular Whisper
                self.speech_recognizer = RealtimeSpeechRecognizer(
                    model_size=model_size,
                    language=None  # Auto-detect
                )
            
            # Load Whisper model in separate thread to avoid blocking
            self.worker_thread = QThread()
            
            # Load model
            print("[INFO] Loading Whisper model (this may take a moment)...")
            if not self.speech_recognizer.load_model():
                self.error_occurred.emit("Failed to load speech recognition model")
                return False
            
            # Start audio capture with callback
            if not self.audio_capture.start_recording(self._on_audio_chunk):
                self.error_occurred.emit("Failed to start audio capture")
                return False
            
            # Start audio level monitoring
            self._start_audio_monitoring()
            
            self.is_active = True
            print("[OK] Video translation service started")
            return True
            
        except Exception as e:
            error_msg = f"Failed to start video translation: {e}"
            print(f"[ERROR] {error_msg}")
            import traceback
            traceback.print_exc()
            self.error_occurred.emit(error_msg)
            return False
    
    def stop(self):
        """Stop video translation service"""
        if not self.is_active:
            return
        
        print("[INFO] Stopping video translation service...")
        
        # Stop audio monitoring
        if self.monitor_timer:
            self.monitor_timer.stop()
            self.monitor_timer = None
        
        # Stop audio capture
        if self.audio_capture:
            self.audio_capture.stop_recording()
        
        # Clear speech recognizer buffer
        if self.speech_recognizer:
            self.speech_recognizer.clear_buffer()
        
        # Clear context
        self.recent_translations = []
        
        self.is_active = False
        print("[OK] Video translation service stopped")
    
    def _start_audio_monitoring(self):
        """Start monitoring audio levels"""
        from PyQt5.QtCore import QTimer
        self.monitor_timer = QTimer()
        self.monitor_timer.timeout.connect(self._emit_audio_level)
        self.monitor_timer.start(100)  # Update every 100ms
    
    def _emit_audio_level(self):
        """Emit current audio level"""
        if self.audio_capture and self.is_active:
            current, peak = self.audio_capture.get_audio_level()
            self.audio_level.emit(current, peak)
    
    def _on_audio_chunk(self, audio_data):
        """
        Callback when new audio chunk is available
        
        Args:
            audio_data: numpy array of audio samples
        """
        if not self.is_active:
            return
        
        try:
            # Add audio to recognizer
            result = self.speech_recognizer.add_audio(audio_data)
            
            # If we have a transcription
            if result and result.get('text'):
                original_text = result['text'].strip()
                detected_lang = result.get('language', 'unknown')
                
                # Skip if text is too short (likely noise)
                if len(original_text) < 3:
                    return
                
                print(f"[STT] Detected ({detected_lang}): {original_text}")
                
                # Build context for better translation
                context = self._build_context()
                
                # Translate with AI-powered deep understanding and context
                success, translation_result = self.translator.translate_with_detection(
                    original_text,
                    self.target_language,
                    context=context  # Pass conversation context for coherent translations
                )
                
                if success:
                    translated_text = translation_result.get('translated_text', '')
                    print(f"[TRANS] Translated: {translated_text}")
                    
                    # Store in context
                    self._add_to_context(original_text, translated_text)
                    
                    # Emit caption signal
                    self.caption_ready.emit(original_text, translated_text)
                else:
                    print(f"[WARN] Translation failed: {translation_result}")
                    
        except Exception as e:
            print(f"[ERROR] Audio processing error: {e}")
            import traceback
            traceback.print_exc()
    
    def _build_context(self):
        """Build context string from recent translations"""
        if not self.recent_translations:
            return None
        
        # Build richer context with both original and translated text
        context_parts = []
        for orig, trans in self.recent_translations[-self.max_context_items:]:
            context_parts.append(f"{orig} → {trans}")
        
        return " | ".join(context_parts)
    
    def _add_to_context(self, original, translated):
        """Add translation to context history"""
        self.recent_translations.append((original, translated))
        
        # Keep only recent items
        if len(self.recent_translations) > self.max_context_items:
            self.recent_translations.pop(0)
    
    def set_target_language(self, language_code):
        """Change target translation language"""
        self.target_language = language_code
        print(f"[INFO] Target language changed to: {language_code}")
