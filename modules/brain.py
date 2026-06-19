"""Groq Llama brain with strict JSON output."""
from typing import Optional, Dict
from groq import Groq
import config
from utils.helpers import setup_logger, clean_json_response

logger = setup_logger(__name__)

try:
    client = Groq(api_key=config.GROQ_API_KEY)
except Exception as e:
    logger.error(f"Failed to initialize Groq client: {e}")
    client = None

def parse_command(user_input: str, context: Optional[str] = None) -> Optional[Dict]:
    """Send user input to Groq and parse JSON command."""
    if not client:
        logger.error("Groq client not initialized")
        return {"tool": "error", "target": "API not configured"}
    
    try:
        prompt = f"{config.SYSTEM_PROMPT}\n\nUser command: {user_input}"
        if context:
            prompt += f"\nContext: {context}"
        
        response = client.chat.completions.create(
            model=config.GROQ_MODEL_BRAIN,
            messages=[{"role": "user", "content": prompt}],
            temperature=config.GROQ_TEMPERATURE,
            max_tokens=150
        )
        raw_text = response.choices[0].message.content
        
        logger.info(f"Groq raw: {raw_text}")
        
        command = clean_json_response(raw_text)
        
        if command and "tool" in command:
            logger.info(f"Parsed command: {command}")
            return command
        
        logger.warning("Invalid command format")
        return {"tool": "error", "target": "invalid response"}
    
    except Exception as e:
        logger.error(f"Brain processing failed: {e}")
        return {"tool": "error", "target": str(e)}

def parse_command_with_vision(user_input: str, image_path: str) -> Optional[Dict]:
    """Send user input + image to Groq Vision."""
    if not client:
        logger.error("Groq client not initialized")
        return {"tool": "error", "target": "API not configured"}
    
    try:
        import base64
        with open(image_path, 'rb') as f:
            image_data = base64.b64encode(f.read()).decode('utf-8')
        
        prompt = f"{config.SYSTEM_PROMPT}\n\nUser command: {user_input}\nAnalyze the image and respond with appropriate JSON command."
        
        response = client.chat.completions.create(
            model=config.GROQ_VISION_MODEL,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_data}"}}
                ]
            }],
            temperature=config.GROQ_TEMPERATURE
        )
        raw_text = response.choices[0].message.content
        
        logger.info(f"Groq Vision raw: {raw_text}")
        
        command = clean_json_response(raw_text)
        return command if command else {"tool": "error", "target": "vision failed"}
    
    except FileNotFoundError:
        logger.error(f"Image file not found: {image_path}")
        return {"tool": "error", "target": "image not found"}
    except Exception as e:
        logger.error(f"Vision processing failed: {e}")
        return {"tool": "error", "target": str(e)}
