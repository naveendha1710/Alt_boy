"""Vision capabilities - eyes of Jarvis."""
import cv2
from PIL import ImageGrab
from pathlib import Path
from typing import Optional
import config
from utils.helpers import setup_logger

logger = setup_logger(__name__)

_sentry_active = False
_sentry_thread = None

def see_screen() -> Optional[str]:
    """Capture screenshot and save to temp."""
    try:
        screenshot = ImageGrab.grab()
        filepath = config.TEMP_DIR / "screenshot.png"
        screenshot.save(filepath)
        logger.info("Screenshot saved: %s", filepath)
        return str(filepath)
    except Exception as e:
        logger.error("Screenshot failed: %s", e)
        return None

def capture_webcam() -> Optional[str]:
    """Capture single frame from webcam."""
    cap = None
    try:
        cap = cv2.VideoCapture(0)
        ret, frame = cap.read()
        
        if ret:
            filepath = config.TEMP_DIR / "webcam.jpg"
            cv2.imwrite(str(filepath), frame)
            logger.info("Webcam captured: %s", filepath)
            return str(filepath)
        return None
    except Exception as e:
        logger.error("Webcam capture failed: %s", e)
        return None
    finally:
        if cap:
            cap.release()

def sentry_mode(action: str = "start") -> bool:
    """Start/stop sentry mode (face detection loop)."""
    global _sentry_active, _sentry_thread
    
    if action == "start":
        if _sentry_active:
            logger.warning("Sentry mode already active")
            return False
        
        _sentry_active = True
        
        import threading
        _sentry_thread = threading.Thread(target=_sentry_loop, daemon=True)
        _sentry_thread.start()
        
        logger.info("Sentry mode activated")
        return True
    
    if action == "stop":
        _sentry_active = False
        logger.info("Sentry mode deactivated")
        return True
    
    return False

def _sentry_loop():
    """Background loop for sentry mode."""
    global _sentry_active
    
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    cap = None
    
    logger.info("Sentry loop started")
    
    try:
        cap = cv2.VideoCapture(0)
        
        while _sentry_active:
            ret, frame = cap.read()
            if not ret:
                continue
            
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.3, 5)
            
            if len(faces) > 0:
                filepath = config.TEMP_DIR / "INTRUDER.jpg"
                cv2.imwrite(str(filepath), frame)
                logger.warning("INTRUDER DETECTED! Saved to %s", filepath)
                
                from modules.speak import speak
                speak("Intruder detected!")
                
                _sentry_active = False
                break
            
            cv2.waitKey(500)
    
    except Exception as e:
        logger.error("Sentry loop error: %s", e)
    finally:
        if cap:
            cap.release()
        logger.info("Sentry loop stopped")
