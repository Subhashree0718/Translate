"""
AI Translator - Context-aware natural translation using Google Gemini
ENHANCED: Deep understanding and meaningful sentence generation
"""
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    print("[WARN] Google Gemini AI not available. Install: pip install google-generativeai")

from langdetect import detect, LangDetectException
from config import SUPPORTED_LANGUAGES
import os


class AITranslator:
    def __init__(self, api_key=None):
        self.api_key = api_key
        self.model = None
        
        if GEMINI_AVAILABLE and api_key:
            try:
                genai.configure(api_key=api_key)
                # Try available Gemini models in order of preference (based on speed and availability)
                models_to_try = [
                    'gemini-flash-latest',    # Latest fast model
                    'gemini-2.5-flash',       # Gemini 2.5 Flash
                    'gemini-2.0-flash',       # Gemini 2.0 Flash
                    'gemini-1.5-flash',       # Gemini 1.5 Flash
                    'gemini-pro-latest',      # Latest Pro
                    'gemini-1.5-flash-latest',
                    'gemini-pro',             # Stable version
                ]
                
                for model_name in models_to_try:
                    try:
                        self.model = genai.GenerativeModel(
                            model_name,
                            generation_config={
                                'temperature': 0.3,  # Lower for more consistent translations
                                'top_p': 0.8,
                                'top_k': 40,
                                'max_output_tokens': 200,  # Enough for translations
                            }
                        )
                        print(f"[OK] Gemini AI translator initialized with {model_name}")
                        break
                    except Exception as e:
                        continue
                
                if not self.model:
                    print("[WARN] No compatible Gemini model found")
                    
            except Exception as e:
                print(f"[WARN] Failed to initialize Gemini: {e}")
                self.model = None
    
    def detect_language(self, text):
        """Detect the language of the input text"""
        try:
            lang_code = detect(text)
            lang_name = SUPPORTED_LANGUAGES.get(lang_code, "Unknown")
            return True, lang_code, lang_name
        except LangDetectException:
            return True, 'en', 'English (default)'
        except Exception as e:
            return False, None, str(e)
    
    def translate_with_detection(self, text, target_lang='en', context=None):
        """
        Wrapper method for backward compatibility that uses advanced AI contextual translation
        
        Args:
            text: Text to translate
            target_lang: Target language code
            context: Optional conversation context from previous translations
        
        Returns:
            tuple: (success: bool, result: dict or error: str)
        """
        return self.translate_with_context(text, target_lang, context)
    
    def translate_with_context(self, text, target_lang='en', context=None):
        """
        AI-powered translation that UNDERSTANDS context and generates meaningful sentences
        
        Args:
            text: Text to translate
            target_lang: Target language code
            context: Optional conversation context from previous translations
        
        Returns:
            tuple: (success: bool, result: dict or error: str)
        """
        # Detect source language
        detect_success, source_lang, source_name = self.detect_language(text)
        
        if not detect_success:
            source_lang = 'auto'
            source_name = 'Auto-detected'
        
        target_lang_name = SUPPORTED_LANGUAGES.get(target_lang, target_lang.upper())
        
        # Check if AI is available
        if not self.model:
            return False, "Gemini AI not configured. Using basic translation."
        
        # Check if source and target are the same
        if source_lang == target_lang:
            return True, {
                'translated_text': text,
                'original_text': text,
                'source_lang': source_lang,
                'source_lang_name': source_name,
                'target_lang': target_lang,
                'target_lang_name': target_lang_name,
                'note': 'Source and target languages are the same'
            }
        
        try:
            # Detect if it's a single word or a sentence
            word_count = len(text.strip().split())
            is_single_word = word_count == 1
            
            # Build context-aware prompt
            context_note = ""
            if context:
                context_note = f"\nPREVIOUS CONTEXT: {context}\n(Use this to understand references, pronouns, and topic continuity)"
            
            # Create enhanced AI prompt for natural translation
            if is_single_word:
                # For single words: Smart translation or transliteration
                prompt = f"""Translate this word to {target_lang_name}.

Instructions:
- If it's a common word: provide the natural {target_lang_name} translation
- If it's a proper noun (name, place, brand, food): transliterate it (write in {target_lang_name} script)
- If it's technical jargon: keep it as-is or transliterate
- Provide ONLY the translated word, nothing else
{context_note}

Word: "{text}"

{target_lang_name}:"""
            else:
                # For sentences: Deep understanding and natural rewriting
                prompt = f"""You are an expert translator. Your task is to understand the MEANING and INTENT of this speech, then express it naturally in {target_lang_name}.
{context_note}

CRITICAL INSTRUCTIONS:
1. UNDERSTAND THE CONTEXT: What is the speaker really trying to say? What's the main idea?
2. CAPTURE THE INTENT: Are they explaining, describing, instructing, or conversing?
3. TRANSLATE NATURALLY: Write it as a native {target_lang_name} speaker would naturally express this idea
4. DON'T translate word-by-word - that creates awkward sentences
5. For proper nouns (names, places, products, brands): transliterate them in {target_lang_name} script
6. For technical terms: keep technical accuracy but use natural phrasing
7. If the sentence is incomplete or cut off, translate what makes sense
8. Keep the same tone (formal/casual) as the original
9. If previous context exists, understand how this sentence relates to it (pronouns, references, etc.)

PROVIDE ONLY THE NATURAL {target_lang_name} TRANSLATION - NO explanations, NO notes.

Original speech: "{text}"

Natural {target_lang_name} translation:"""

            # Generate translation with retry logic
            max_retries = 2
            for attempt in range(max_retries):
                try:
                    response = self.model.generate_content(prompt)
                    translated_text = response.text.strip()
                    
                    # Remove common wrapper phrases if present
                    translated_text = translated_text.replace('Translation:', '').strip()
                    translated_text = translated_text.replace(f'{target_lang_name}:', '').strip()
                    translated_text = translated_text.strip('"').strip("'").strip()
                    
                    result = {
                        'translated_text': translated_text,
                        'original_text': text,
                        'source_lang': source_lang,
                        'source_lang_name': source_name,
                        'target_lang': target_lang,
                        'target_lang_name': target_lang_name,
                        'method': f'AI-Natural ({"Word" if is_single_word else "Contextual"})'
                    }
                    
                    print(f"[AI] Natural translation: {text[:50]}... → {translated_text[:50]}...")
                    return True, result
                    
                except Exception as e:
                    if attempt < max_retries - 1:
                        print(f"[WARN] AI translation attempt {attempt + 1} failed, retrying...")
                        continue
                    else:
                        raise e
            
        except Exception as e:
            print(f"[ERROR] AI translation failed: {e}")
            return False, f"AI translation failed: {str(e)}"
