"""Main orchestrator - Wake word loop and command routing."""
import asyncio
import os
import pyaudio
import numpy as np
import config
from modules.listen import transcribe_audio
from modules.brain import parse_command, parse_command_with_vision
from modules.speak import speak
from modules import hands, senses
from utils.helpers import setup_logger, load_memory, save_memory

logger = setup_logger(__name__)

try:
    from openwakeword.model import Model
    oww_model = Model(wakeword_models=[config.WAKE_WORD], inference_framework="tflite")
    USE_WAKE_WORD = True
    logger.info("Wake word '%s' loaded successfully", config.WAKE_WORD)
except Exception as e:
    logger.warning("Wake word disabled: %s", e)
    USE_WAKE_WORD = False
    oww_model = None

def listen_for_wake_word() -> bool:
    """Listen for wake word or Enter key."""
    if not USE_WAKE_WORD:
        logger.info("Press ENTER to activate Jarvis...")
        try:
            input()
            return True
        except KeyboardInterrupt:
            return False
    
    p = None
    stream = None
    try:
        p = pyaudio.PyAudio()
        stream = p.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=config.SAMPLE_RATE,
            input=True,
            frames_per_buffer=config.CHUNK_SIZE
        )
        
        logger.info("Listening for wake word: '%s'...", config.WAKE_WORD)
        
        while True:
            audio_chunk = np.frombuffer(stream.read(config.CHUNK_SIZE), dtype=np.int16)
            
            prediction = oww_model.predict(audio_chunk)
            
            for wake_word, score in prediction.items():
                if score >= config.WAKE_WORD_THRESHOLD:
                    logger.info("Wake word detected! Score: %s", score)
                    return True
    
    except KeyboardInterrupt:
        return False
    except Exception as e:
        logger.error("Wake word detection error: %s", e)
        return False
    finally:
        if stream:
            stream.stop_stream()
            stream.close()
        if p:
            p.terminate()

def record_command(duration: int = 5) -> bytes:
    """Record audio command after wake word."""
    p = None
    stream = None
    try:
        p = pyaudio.PyAudio()
        stream = p.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=config.SAMPLE_RATE,
            input=True,
            frames_per_buffer=1024
        )
        
        logger.info("Recording command...")
        frames = []
        
        for _ in range(0, int(config.SAMPLE_RATE / 1024 * duration)):
            data = stream.read(1024)
            frames.append(data)
        
        return b''.join(frames)
    finally:
        if stream:
            stream.stop_stream()
            stream.close()
        if p:
            p.terminate()


def route_command(command: dict) -> bool:
    """Route parsed command to appropriate function."""
    tool = command.get("tool")
    target = command.get("target")
    
    logger.info("Routing: %s -> %s", tool, target)
    
    try:
        if tool == "multi":
            # Handle multiple commands
            if isinstance(target, list):
                results = []
                for cmd in target:
                    result = route_command(cmd)
                    results.append(result)
                return all(results)
            return False
        
        if tool == "chat":
            speak(str(target))
            return True
        
        if tool == "set_volume":
            return hands.set_volume(int(target))
        
        if tool == "open_app":
            return hands.open_app(str(target))
        
        if tool == "close_app":
            return hands.close_app(str(target))
        
        if tool == "play_music":
            return hands.play_music(str(target))
        
        if tool == "search_web":
            return hands.search_web(str(target))
        
        if tool == "type_text":
            return hands.type_text(str(target))
        
        if tool == "delete_file":
            return hands.delete_file(str(target))
        
        if tool == "system_health":
            health = hands.system_health()
            speak(f"CPU at {health.get('cpu_percent')}%, Memory at {health.get('memory_percent')}%")
            return True
        
        if tool == "see_screen":
            screenshot_path = senses.see_screen()
            if screenshot_path:
                speak("Screenshot captured")
                return True
            return False
        
        if tool == "sentry_mode":
            result = senses.sentry_mode(str(target))
            speak(f"Sentry mode {target}")
            return result
        
        if tool == "error":
            speak(f"Error: {target}")
            return False
        
        logger.warning("Unknown tool: %s", tool)
        speak("Command not recognized")
        return False
    
    except (ValueError, TypeError) as e:
        logger.error("Invalid command parameters: %s", e)
        speak("Invalid command")
        return False
    except Exception as e:
        logger.error("Command execution failed: %s", e)
        speak("Command failed")
        return False


async def process_command_async(user_input: str):
    """Process command from text input."""
    try:
        if not user_input:
            speak("Could not understand")
            return
        
        logger.info("User said: %s", user_input)
        
        # Try intent detection first
        from modules.intent import detect_intent, validate_command
        command = detect_intent(user_input)
        
        # Fallback to LLM if intent detection fails
        if not command:
            command = parse_command(user_input)
        
        # Validate command
        if command and validate_command(command):
            success = await route_command_async(command)
            
            memory = load_memory(str(config.MEMORY_FILE))
            memory["last_command"] = {"text": user_input, "command": command, "success": success}
            save_memory(memory, str(config.MEMORY_FILE))
        else:
            speak("Invalid command")
    
    except Exception as e:
        logger.error("Command processing error: %s", e)
        speak("An error occurred")

async def route_command_async(command: dict) -> bool:
    """Route parsed command to appropriate function (async version)."""
    tool = command.get("tool")
    target = command.get("target")
    
    logger.info("Routing: %s -> %s", tool, target)
    
    try:
        if tool == "multi":
            if isinstance(target, list):
                results = []
                last_result = None
                for cmd in target:
                    if cmd:
                        # Pass last result as context for chaining
                        if last_result and isinstance(last_result, str):
                            if cmd.get('tool') == 'move_file' and isinstance(cmd.get('target'), dict):
                                if not os.path.isabs(cmd['target'].get('source', '')):
                                    cmd['target']['source'] = last_result
                            elif cmd.get('tool') == 'open_file':
                                cmd['target'] = last_result
                        result = await route_command_async(cmd)
                        results.append(result)
                        if isinstance(result, str):
                            last_result = result
                        await asyncio.sleep(2)
                return all(r for r in results if isinstance(r, bool))
            return False
        
        if tool == "chat":
            speak(str(target))
            return True
        
        if tool == "set_volume":
            return hands.set_volume(int(target))
        
        if tool == "open_app":
            return hands.open_app(str(target))
        
        if tool == "switch_app":
            return hands.switch_app(str(target))
        
        if tool == "open_file":
            return hands.open_file(str(target))
        
        if tool == "read_file":
            content = hands.read_file(str(target))
            speak(f"The file contains: {content[:200]}")
            return True
        
        if tool == "analyze_file":
            content = hands.read_file(str(target))
            from modules.brain import parse_command
            analysis = parse_command(f"Summarize this content in 2 sentences: {content[:500]}")
            if analysis and analysis.get('tool') == 'chat':
                speak(analysis.get('target', 'File analyzed'))
            else:
                speak(f"This file contains data about {content[:100]}")
            return True
        
        if tool == "close_app":
            return hands.close_app(str(target))
        
        if tool == "restart_app":
            speak(f"Restarting {target}")
            return hands.restart_app(str(target))
        
        if tool == "list_apps":
            apps = hands.list_apps()
            top_apps = apps[:10]
            app_list = ", ".join(top_apps)
            speak(f"Top 10 running apps: {app_list}")
            return True
        
        if tool == "kill_process":
            result = hands.kill_process(str(target))
            if result:
                speak(f"Process {target} terminated")
            else:
                speak(f"Failed to kill {target}")
            return result
        
        if tool == "check_app":
            result = hands.check_app(str(target))
            if "browser" in str(target).lower():
                if result:
                    speak("Yes, a browser is running")
                else:
                    speak("No browser is running")
            else:
                if result:
                    speak(f"{target} is running")
                else:
                    speak(f"{target} is not running")
            return result
        
        if tool == "uninstall_app":
            return hands.uninstall_app(str(target))
        
        if tool == "play_music":
            result = await hands.play_music_async(str(target))
            return result
        
        if tool == "search_web":
            result = await hands.search_web_async(str(target))
            return result
        
        if tool == "search_files":
            return hands.search_files(str(target))
        
        if tool == "type_text":
            return hands.type_text(str(target))
        
        if tool == "delete_file":
            result = hands.delete_file(str(target))
            if result:
                speak("File deleted")
            return result
        
        if tool == "create_file":
            result = hands.create_file(target if isinstance(target, dict) else {"name": str(target)})
            if result:
                speak("File created")
                return result
            return False
        
        if tool == "rename_file":
            result = hands.rename_file(target if isinstance(target, dict) else {})
            if result:
                speak("File renamed")
            return result
        
        if tool == "copy_file":
            result = hands.copy_file(target if isinstance(target, dict) else {})
            if result:
                speak("File copied")
            return result
        
        if tool == "move_file":
            result = hands.move_file(target if isinstance(target, dict) else {})
            if result:
                speak("File moved")
            return result
        
        if tool == "system_health":
            health = hands.system_health()
            speak(f"CPU at {health.get('cpu_percent')}%, Memory at {health.get('memory_percent')}%")
            return True
        
        if tool == "shutdown":
            speak("Shutting down in 5 seconds")
            return hands.shutdown_system()
        
        if tool == "restart":
            speak("Restarting in 5 seconds")
            return hands.restart_system()
        
        if tool == "sleep":
            speak("Going to sleep")
            return hands.sleep_system()
        
        if tool == "lock_screen":
            speak("Locking screen")
            return hands.lock_screen()
        
        if tool == "see_screen":
            screenshot_path = senses.see_screen()
            if screenshot_path:
                speak("Screenshot captured")
                return True
            return False
        
        if tool == "fullscreen":
            import time
            time.sleep(1)
            hands.press_keys("f11")
            speak("Fullscreen mode")
            return True
        
        if tool == "minimize_window":
            import time
            time.sleep(1)
            hands.minimize_window()
            speak("Window minimized")
            return True
        
        if tool == "maximize_window":
            import time
            time.sleep(1)
            hands.maximize_window()
            speak("Window maximized")
            return True
        
        if tool == "restore_window":
            import time
            time.sleep(1)
            hands.restore_window()
            speak("Window restored")
            return True
        
        if tool == "sentry_mode":
            result = senses.sentry_mode(str(target))
            speak(f"Sentry mode {target}")
            return result
        
        if tool == "error":
            speak(f"Error: {target}")
            return False
        
        logger.warning("Unknown tool: %s", tool)
        speak("Command not recognized")
        return False
    
    except (ValueError, TypeError) as e:
        logger.error("Invalid command parameters: %s", e)
        speak("Invalid command")
        return False
    except Exception as e:
        logger.error("Command execution failed: %s", e)
        speak("Command failed")
        return False

def main():
    """Main loop - Text input for commands."""
    logger.info("=== JARVIS INITIALIZED ===")
    speak("Jarvis online")
    
    while True:
        try:
            logger.info("Type your command...")
            user_input = input("\nYou: ").strip()
            
            if user_input.lower() in ['exit', 'quit']:
                logger.info("Shutting down...")
                speak("Goodbye")
                break
            
            if user_input:
                asyncio.run(process_command_async(user_input))
        
        except KeyboardInterrupt:
            logger.info("Shutting down...")
            speak("Goodbye")
            break
        
        except Exception as e:
            logger.error("Main loop error: %s", e)
            continue

if __name__ == "__main__":
    main()
