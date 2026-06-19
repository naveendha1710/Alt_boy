"""Groq Whisper STT implementation."""
import io
import wave
from typing import Optional
from groq import Groq
import config
from utils.helpers import setup_logger

logger = setup_logger(__name__)

try:
    groq_client = Groq(api_key=config.GROQ_API_KEY)
except Exception as e:
    logger.error("Failed to initialize Groq client: %s", e)
    groq_client = None

def transcribe_audio(audio_data: bytes, sample_rate: int = 16000) -> Optional[str]:
    """Transcribe audio using Groq Whisper V3."""
    if not groq_client:
        logger.error("Groq client not initialized")
        return None
    
    wav_buffer = None
    try:
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_data)
        
        wav_buffer.seek(0)
        wav_buffer.name = "audio.wav"
        
        transcription = groq_client.audio.transcriptions.create(
            file=wav_buffer,
            model=config.GROQ_MODEL,
            response_format="text",
            language="en"
        )
        
        result = transcription.strip()
        logger.info("Transcribed: %s", result)
        return result
    
    except Exception as e:
        logger.error("Transcription failed: %s", e)
        return None
    finally:
        if wav_buffer:
            wav_buffer.close()
