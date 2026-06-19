"""Intent detection and routing system."""
import re
from typing import Dict, Optional
from utils.helpers import setup_logger

logger = setup_logger(__name__)

# Intent patterns with priority
INTENT_PATTERNS = {
    # File operations
    "open_file": [
        r"open\s+(?:file|document)\s+(.+)",
        r"launch\s+file\s+(.+)",
    ],
    "analyze_file": [
        r"(?:open|read)\s+(?:file|document)\s+(.+)\s+and\s+(?:tell|explain|describe|what)",
        r"what(?:'s| is)\s+in\s+(?:file|document)\s+(.+)",
        r"tell\s+me\s+about\s+(?:file|document)\s+(.+)",
    ],
    "search_files": [
        r"(?:find|search|locate)\s+(?:file|document)\s+(.+)",
        r"where\s+is\s+(?:file|document)\s+(.+)",
    ],
    "delete_file": [
        r"delete\s+(?:file|folder)\s+[\"']?(.+?)[\"']?$",
        r"remove\s+(?:file|folder)\s+(.+)",
    ],
    
    # App operations
    "open_app": [
        r"^open\s+(?!file|document)(\w+)(?:\s+app)?$",
        r"^launch\s+(\w+)$",
        r"^start\s+(\w+)$",
    ],
    "switch_app": [
        r"switch\s+to\s+(\w+)",
        r"go\s+to\s+(\w+)",
        r"focus\s+(\w+)",
    ],
    "close_app": [
        r"close\s+(\w+)",
        r"quit\s+(\w+)",
        r"exit\s+(\w+)",
    ],
    "restart_app": [
        r"restart\s+(.+?)(?:\s+app)?$",
        r"relaunch\s+(.+)",
        r"reload\s+(.+)",
    ],
    "list_apps": [
        r"list\s+(?:running\s+)?(?:apps|applications)",
        r"show\s+(?:running\s+)?(?:apps|applications)",
        r"what(?:'s| is)\s+running",
    ],
    "kill_process": [
        r"kill\s+(?:process\s+)?(.+)",
        r"terminate\s+(.+)",
        r"force\s+close\s+(.+)",
        r"end\s+(?:task|process)\s+(.+)",
    ],
    "check_app": [
        r"(?:is|check if)\s+([a-z]+)\s+(?:is\s+)?running",
        r"check\s+([a-z]+)(?:\s+app)?$",
        r"(?:is|are)\s+([a-z]+)\s+(?:open|active)",
    ],
    "uninstall_app": [
        r"(?:uninstall|remove|delete)\s+(?:app|application)\s+(.+)",
    ],
    
    # Web & Media
    "search_web": [
        r"search\s+(?:for|about)?\s*(.+)",
        r"google\s+(.+)",
        r"look\s+up\s+(.+)",
    ],
    "play_music": [
        r"play\s+(?:song|music)?\s*(.+)",
        r"play\s+(.+)\s+on\s+youtube",
    ],
    
    # System controls
    "set_volume": [
        r"(?:set|change)\s+volume\s+(?:to\s+)?(\d+)",
        r"volume\s+(\d+)",
        r"make\s+volume\s+(\d+)",
    ],
    "system_health": [
        r"system\s+(?:health|status|info)",
        r"check\s+system",
        r"how(?:'s| is)\s+(?:my\s+)?(?:system|computer|pc)",
    ],
    "shutdown": [
        r"(?:shutdown|shut down|power off)\s+(?:computer|pc|system)?",
        r"turn\s+off\s+(?:computer|pc|system)",
    ],
    "restart": [
        r"(?:restart|reboot)\s+(?:computer|pc|system)$",
    ],
    "sleep": [
        r"(?:sleep|hibernate)\s+(?:computer|pc|system)?",
        r"put\s+(?:computer|pc|system)\s+to\s+sleep",
    ],
    "lock_screen": [
        r"lock\s+(?:screen|computer|pc)",
        r"lock\s+my\s+(?:screen|computer|pc)",
    ],
    
    # Screen & Display
    "see_screen": [
        r"(?:take|capture)\s+(?:a\s+)?screenshot",
        r"screenshot",
        r"capture\s+screen",
    ],
    "fullscreen": [
        r"(?:make|go|switch to)\s+(\w+)\s+fullscreen",
        r"fullscreen\s+(\w+)",
        r"^fullscreen$",
        r"^f11$",
    ],
    "minimize_window": [
        r"^minimize\s+(\w+)$",
        r"^minimize\s+(?:window|screen)$",
        r"^minimize$",
    ],
    "maximize_window": [
        r"^maximize\s+(\w+)$",
        r"^maximize\s+(?:window|screen)$",
        r"^maximize$",
    ],
    "restore_window": [
        r"^restore\s+(\w+)$",
        r"^restore\s+(?:window|screen)$",
        r"^restore$",
    ],
    "brightness": [
        r"(?:set|change)\s+brightness\s+(?:to\s+)?(\d+)",
        r"brightness\s+(\d+)",
    ],
    
    # Text operations
    "type_text": [
        r"type\s+(.+)",
        r"write\s+(.+)",
        r"enter\s+text\s+(.+)",
    ],
    
    # Multi-command
    "multi_command": [
        r"(.+)\s+and\s+(.+)",
    ],
}

def detect_intent(user_input: str) -> Dict:
    """Detect intent from user input using pattern matching."""
    user_input = user_input.lower().strip()
    
    # Special case: open app and minimize/maximize/restore (check BEFORE other patterns)
    window_action_match = re.search(r"open\s+(.+?)\s+and\s+(minimi[sz]e|maximi[sz]e|restore)(?:\s+it)?", user_input, re.IGNORECASE)
    if window_action_match:
        app_name = window_action_match.group(1).strip()
        action = window_action_match.group(2).lower()
        # Normalize spelling
        if 'minim' in action:
            action = 'minimize'
        elif 'maxim' in action:
            action = 'maximize'
        logger.info("Multi-command detected: open %s + %s", app_name, action)
        return {
            "tool": "multi",
            "target": [
                {"tool": "open_app", "target": app_name},
                {"tool": f"{action}_window", "target": None}
            ],
            "confidence": 0.95
        }
    
    # Special case: app + fullscreen
    fullscreen_match = re.search(r"(?:switch to|open|make)\s+(\w+)\s+(?:full\s*screen|fullscreen)", user_input, re.IGNORECASE)
    if fullscreen_match:
        app_name = fullscreen_match.group(1)
        return {
            "tool": "multi",
            "target": [
                {"tool": "open_app", "target": app_name},
                {"tool": "fullscreen", "target": None}
            ],
            "confidence": 0.95
        }
    
    # Check each intent pattern
    for intent, patterns in INTENT_PATTERNS.items():
        if intent == "multi_command":
            continue
        for pattern in patterns:
            match = re.search(pattern, user_input, re.IGNORECASE)
            if match:
                target = match.group(1) if match.groups() else None
                logger.info("Intent detected: %s -> %s", intent, target)
                return {
                    "tool": intent,
                    "target": target,
                    "confidence": 0.95
                }
    
    # Fallback to LLM if no pattern matches
    logger.info("No pattern match, using LLM fallback")
    return None

def validate_command(command: Dict) -> bool:
    """Validate command before execution."""
    if not command or "tool" not in command:
        return False
    
    tool = command.get("tool")
    target = command.get("target")
    
    # Validation rules
    if tool == "set_volume":
        try:
            vol = int(target)
            return 0 <= vol <= 100
        except (ValueError, TypeError):
            return False
    
    if tool == "delete_file" and not target:
        return False
    
    if tool == "uninstall_app" and not target:
        return False
    
    return True
