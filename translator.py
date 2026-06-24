from deep_translator import GoogleTranslator
from typing import Dict, Optional
from functools import lru_cache

@lru_cache(maxsize=1)
def get_supported_languages() -> Dict[str, str]:
    """Returns a dictionary of supported languages and their ISO codes."""
    # Using lru_cache is more Pythonic for static API data
    return GoogleTranslator().get_supported_languages(as_dict=True)

def translate_text(text: str, source_language: str = 'auto', target_language: str = 'en') -> str:
    """
    Translates the given text into the target language.
    
    Args:
        text: The string to translate.
        source_language: The ISO 639-1 code for the source language (default 'auto').
        target_language: The ISO 639-1 code for the target language (e.g., 'es', 'fr', 'de').
        
    Returns:
        The translated text or an error message.
    """
    if not text.strip():
        return ""

    try:
        # Use a single instance for the operation
        translated = GoogleTranslator(source=source_language, target=target_language).translate(text)
        if not translated:
            raise ValueError("Empty response from translation service.")
        return str(translated)
    except ValueError as ve:
        return f"Error: {ve}"
    except Exception as e:
        # Log the actual error for debugging but return a clean string
        raise Exception(f"Service unavailable: {str(e)}")

def detect_language(text: str) -> Optional[str]:
    """
    Detects the language of the given text.

    Args:
        text: The string to detect language for.

    Returns:
        The ISO 639-1 code of the detected language, or None if detection fails.
    """
    if not text.strip():
        return None
    try:
        return GoogleTranslator().detect(text)
    except Exception:
        return None

if __name__ == "__main__":
    # Example usage
    original_text = "Hello, world! Software engineering is exciting."
    target = "fr"
    
    result = translate_text(original_text, target_language=target)
    print(f"Text: {original_text}")
    print(f"Target Language Code: {target}")
    print(f"Result: {result}")

    # Test language detection
    detected = detect_language("Bonjour le monde")
    print(f"Detected language for 'Bonjour le monde': {detected}")

    # --- Debugging Supported Languages ---
    print("\n--- Debugging Supported Languages ---")
    supported_langs = get_supported_languages()
    print(f"Total supported languages: {len(supported_langs)}")
    
    found_turkmen = False
    for name, code in supported_langs.items():
        if 'turkmen' in name.lower():
            print(f"Found potential Turkmen: '{name}' (Code: '{code}')")
            found_turkmen = True
            # Optional: Test translation to Turkmen
            # try:
            #     test_translation = translate_text("Hello, how are you?", target_language=code)
            #     print(f"Test translation to {name}: {test_translation}")
            # except Exception as e:
            #     print(f"Error translating test phrase to {name}: {e}")
    
    if not found_turkmen:
        print("Could not find 'turkmen' or similar in the list of supported languages.")
        print("This might indicate that deep-translator or the underlying Google Translate API does not list it, or uses a different naming convention.")
    print("-----------------------------------")