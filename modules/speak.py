"""TTS implementation with fallback."""
from utils.helpers import setup_logger

logger = setup_logger(__name__)

def speak(text: str) -> bool:
    """Speak text using pyttsx3 (offline fallback)."""
    engine = None
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
        logger.info("Spoke: %s", text)
        return True
    except Exception as e:
        logger.error("TTS failed: %s", e)
        print(f"[JARVIS]: {text}")
        return False
    finally:
        if engine:
            try:
                engine.stop()
            except Exception:
                pass
