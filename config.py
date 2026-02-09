"""
Configuration and constants for Screen Translator
"""
import os
from pathlib import Path

# Application Info
APP_NAME = "Screen Translator"
APP_VERSION = "1.0.0"

# Paths
BASE_DIR = Path(__file__).parent
RESOURCES_DIR = BASE_DIR / "resources"
SETTINGS_FILE = RESOURCES_DIR / "settings.json"

# Default Settings
DEFAULT_SETTINGS = {
    "target_language": "ta",
    "hotkey": "ctrl+shift+t",
    "theme": "dark",
    "tesseract_path": r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    "use_ai_translation": True,  # Use AI for natural translation
    "gemini_api_key": "",  # User can add their Gemini API key (optional)
    
    # Advanced Video Translation Settings
    "ai_context_size": 3,              # Number of previous sentences to remember
    "show_original_text": True,        # Show both original and translation
    "show_caption_history": False,     # Show scrollable history
    "sentence_completion_delay": 0.5,  # Wait time before declaring sentence complete
    "ai_translation_mode": "natural",  # "natural" for contextual AI or "literal" for word-by-word
    "whisper_model_size": "base"       # Whisper model: "tiny", "base", "small", "medium", "large" (base = faster for real-time)
}

# Whisper Model Information
WHISPER_MODELS = {
    "tiny": {
        "name": "Tiny",
        "size": "~75 MB",
        "accuracy": "Good",
        "speed": "Fastest (Real-time)",
        "description": "Fastest model, suitable for quick translations with acceptable accuracy"
    },
    "base": {
        "name": "Base", 
        "size": "~150 MB",
        "accuracy": "Better",
        "speed": "Very Fast",
        "description": "Good balance of speed and accuracy for most use cases"
    },
    "small": {
        "name": "Small",
        "size": "~500 MB", 
        "accuracy": "Much Better (Recommended)",
        "speed": "Fast",
        "description": "Recommended for best accuracy while maintaining good speed"
    },
    "medium": {
        "name": "Medium",
        "size": "~1.5 GB",
        "accuracy": "Excellent",
        "speed": "Moderate",
        "description": "Very high accuracy, slower processing, needs good GPU/CPU"
    },
    "large": {
        "name": "Large",
        "size": "~3 GB",
        "accuracy": "Best Possible",
        "speed": "Slow",
        "description": "Maximum accuracy, very slow, requires powerful GPU"
    }
}

# Supported Languages (ISO 639-1 codes)
SUPPORTED_LANGUAGES = {
    "en": "English",
    "ta": "Tamil",
    "hi": "Hindi",
    "te": "Telugu",
    "ml": "Malayalam",
    "kn": "Kannada",
    "mr": "Marathi",
    "bn": "Bengali",
    "gu": "Gujarati",
    "pa": "Punjabi"
}

# Tesseract Language Codes (for OCR)
TESSERACT_LANG_CODES = {
    "en": "eng",
    "ta": "tam",
    "hi": "hin",
    "te": "tel",
    "ml": "mal",
    "kn": "kan",
    "mr": "mar",
    "bn": "ben",
    "gu": "guj",
    "pa": "pan"
}

# UI Constants
OVERLAY_OPACITY = 0.3
SELECTION_COLOR = "#00ff00"
SELECTION_WIDTH = 2
POPUP_WIDTH = 400
POPUP_MIN_HEIGHT = 150

# Error Messages
ERROR_NO_TEXT = "No readable text found in the selected area."
ERROR_OCR_FAILED = "Failed to extract text. Please try again."
ERROR_TRANSLATION_FAILED = "Translation failed. Please check your internet connection."
ERROR_TESSERACT_NOT_FOUND = "Tesseract OCR not found. Please install it first."

# Tesseract Default Paths (try multiple common locations)
TESSERACT_POSSIBLE_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    r"C:\Tesseract-OCR\tesseract.exe",
]

# OCR Settings
OCR_LANGUAGES = "+".join(TESSERACT_LANG_CODES.values())  # All supported languages
OCR_CONFIG = r'--oem 3 --psm 6'  # LSTM OCR Engine, Assume uniform block of text

# Translation Settings
TRANSLATION_TIMEOUT = 10  # seconds
MAX_RETRY_ATTEMPTS = 3

# Hotkey Settings
DEFAULT_HOTKEY = "<ctrl>+<shift>+t"
