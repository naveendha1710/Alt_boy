"""Utility functions for logging and JSON handling."""
import json
import logging
import re
from typing import Dict, Optional

def setup_logger(name: str) -> logging.Logger:
    """Configure logger with consistent formatting."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s | %(name)s | %(levelname)s | %(message)s',
            datefmt='%H:%M:%S'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    return logger

def clean_json_response(text: str) -> Optional[Dict]:
    """Extract and parse JSON from LLM response, handling markdown and noise."""
    try:
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        text = text.strip()
        
        # Try to parse the entire text first
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        
        # Fallback: extract first JSON object
        match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text)
        if match:
            return json.loads(match.group(0))
        
        return None
    except (json.JSONDecodeError, AttributeError):
        return None

def save_memory(data: Dict, filepath: str) -> bool:
    """Safely write to memory file."""
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        return True
    except (IOError, OSError) as e:
        logging.error("Failed to save memory: %s", e)
        return False

def load_memory(filepath: str) -> Dict:
    """Load memory file with fallback."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (IOError, OSError, json.JSONDecodeError) as e:
        logging.warning("Failed to load memory: %s", e)
        return {}
