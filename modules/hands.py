"""Automation tools - hands of Jarvis."""
import asyncio
import os
from typing import Optional
from AppOpener import open as app_open, close as app_close
import psutil
import pyperclip
import pyautogui
from send2trash import send2trash
from playwright.async_api import async_playwright
from utils.helpers import setup_logger
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

logger = setup_logger(__name__)

def set_volume(level: int) -> bool:
    """Set system volume (0-100)."""
    try:
        level = max(0, min(100, int(level)))
        
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        volume.SetMasterVolumeLevelScalar(level / 100.0, None)
        logger.info("Volume set to %d%%", level)
        return True
            
    except Exception as e:
        logger.error("Volume control failed: %s", e)
        return False

def read_file(filepath: str) -> str:
    """Read file content and return text."""
    try:
        import subprocess
        filepath = filepath.replace('\\\\', '\\')
        filepath = os.path.normpath(filepath)
        
        # If not a full path, search for the file
        if not os.path.isabs(filepath) or not os.path.exists(filepath):
            logger.info("Searching for file: %s", filepath)
            search_paths = [
                os.path.expanduser("~\\Documents"),
                os.path.expanduser("~\\Downloads"),
                os.path.expanduser("~\\Desktop"),
                "Z:\\"
            ]
            
            for search_path in search_paths:
                if not os.path.exists(search_path):
                    continue
                    
                result = subprocess.run(
                    ["powershell", "-Command", 
                     f"Get-ChildItem -Path '{search_path}' -Recurse -Filter '*{filepath}*' -ErrorAction SilentlyContinue | Select-Object -First 1 FullName"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                
                if result.stdout.strip():
                    lines = [l.strip() for l in result.stdout.strip().split('\n') if l.strip() and l.strip() not in ['FullName', '--------']]
                    if lines:
                        filepath = lines[0]
                        logger.info("Found file at: %s", filepath)
                        break
        
        if not os.path.exists(filepath):
            logger.error("File not found: %s", filepath)
            return "File not found"
        
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read(1000)  # Read first 1000 chars
        
        logger.info("Read file: %s", filepath)
        return content
    except Exception as e:
        logger.error("Failed to read file %s: %s", filepath, e)
        return f"Error reading file: {e}"

def open_file(filepath: str) -> bool:
    """Open file with default application."""
    try:
        import subprocess
        filepath = filepath.replace('\\\\', '\\')
        filepath = os.path.normpath(filepath)
        
        # If not a full path, search for the file
        if not os.path.isabs(filepath) or not os.path.exists(filepath):
            logger.info("Searching for file: %s", filepath)
            search_paths = [
                os.path.expanduser("~\\Documents"),
                os.path.expanduser("~\\Downloads"),
                os.path.expanduser("~\\Desktop"),
                "Z:\\"
            ]
            
            for search_path in search_paths:
                if not os.path.exists(search_path):
                    continue
                    
                result = subprocess.run(
                    ["powershell", "-Command", 
                     f"Get-ChildItem -Path '{search_path}' -Recurse -Filter '*{filepath}*' -ErrorAction SilentlyContinue | Select-Object -First 1 FullName"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                
                if result.stdout.strip():
                    lines = [l.strip() for l in result.stdout.strip().split('\n') if l.strip() and l.strip() not in ['FullName', '--------']]
                    if lines:
                        filepath = lines[0]
                        logger.info("Found file at: %s", filepath)
                        break
        
        if not os.path.exists(filepath):
            logger.error("File not found: %s", filepath)
            return False
        
        os.startfile(filepath)
        logger.info("Opened file: %s", filepath)
        return True
    except Exception as e:
        logger.error("Failed to open file %s: %s", filepath, e)
        return False

def open_app(name: str) -> bool:
    """Open application by name."""
    try:
        app_open(name, match_closest=True)
        logger.info("Opened app: %s", name)
        return True
    except Exception as e:
        logger.error("Failed to open %s: %s", name, e)
        return False

def switch_app(name: str) -> bool:
    """Switch to running application window."""
    try:
        import subprocess
        subprocess.run(["powershell", "-Command", 
                       f"(New-Object -ComObject WScript.Shell).AppActivate('{name}')"], 
                      check=False, timeout=2)
        logger.info("Switched to app: %s", name)
        return True
    except Exception as e:
        logger.error("Failed to switch to %s: %s", name, e)
        return False

def close_app(name: str) -> bool:
    """Close application by name."""
    try:
        app_close(name, match_closest=True)
        logger.info("Closed app: %s", name)
        return True
    except Exception as e:
        logger.error("Failed to close %s: %s", name, e)
        return False

def restart_app(name: str) -> bool:
    """Restart application by closing and reopening."""
    try:
        close_app(name)
        import time
        time.sleep(1)
        open_app(name)
        logger.info("Restarted app: %s", name)
        return True
    except Exception as e:
        logger.error("Failed to restart %s: %s", name, e)
        return False

def list_apps() -> list:
    """List running applications."""
    try:
        apps = []
        for proc in psutil.process_iter(['name']):
            try:
                name = proc.info['name']
                if name and name.endswith('.exe'):
                    apps.append(name[:-4])
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        apps = sorted(set(apps))
        logger.info("Found %d running apps", len(apps))
        return apps
    except Exception as e:
        logger.error("Failed to list apps: %s", e)
        return []

def kill_process(identifier: str) -> bool:
    """Kill process by name or PID."""
    try:
        if identifier.isdigit():
            proc = psutil.Process(int(identifier))
            proc.kill()
            logger.info("Killed process PID: %s", identifier)
        else:
            killed = False
            for proc in psutil.process_iter(['name']):
                try:
                    if identifier.lower() in proc.info['name'].lower():
                        proc.kill()
                        killed = True
                        logger.info("Killed process: %s", proc.info['name'])
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            if not killed:
                logger.error("Process not found: %s", identifier)
                return False
        return True
    except Exception as e:
        logger.error("Failed to kill %s: %s", identifier, e)
        return False

def check_app(name: str) -> bool:
    """Check if app is running."""
    try:
        # Handle generic "browser" query
        if "browser" in name.lower():
            browsers = ['chrome', 'firefox', 'msedge', 'opera', 'brave']
            for browser in browsers:
                for proc in psutil.process_iter(['name']):
                    try:
                        if browser in proc.info['name'].lower():
                            logger.info("Browser %s is running", browser)
                            return True
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
            logger.info("No browser is running")
            return False
        
        # Check specific app
        for proc in psutil.process_iter(['name']):
            try:
                if name.lower() in proc.info['name'].lower():
                    logger.info("App %s is running", name)
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        logger.info("App %s is not running", name)
        return False
    except Exception as e:
        logger.error("Failed to check %s: %s", name, e)
        return False

def system_health() -> dict:
    """Get system health metrics."""
    try:
        battery = psutil.sensors_battery()
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        
        health = {
            "battery_percent": battery.percent if battery else "N/A",
            "battery_plugged": battery.power_plugged if battery else "N/A",
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "memory_available_gb": round(memory.available / (1024**3), 2)
        }
        
        logger.info(f"System health: {health}")
        return health
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {}

def shutdown_system() -> bool:
    """Shutdown the computer."""
    try:
        import subprocess
        subprocess.run(["shutdown", "/s", "/t", "5"], check=False)
        logger.info("System shutdown initiated")
        return True
    except Exception as e:
        logger.error("Shutdown failed: %s", e)
        return False

def restart_system() -> bool:
    """Restart the computer."""
    try:
        import subprocess
        subprocess.run(["shutdown", "/r", "/t", "5"], check=False)
        logger.info("System restart initiated")
        return True
    except Exception as e:
        logger.error("Restart failed: %s", e)
        return False

def sleep_system() -> bool:
    """Put computer to sleep."""
    try:
        import subprocess
        subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], check=False)
        logger.info("System sleep initiated")
        return True
    except Exception as e:
        logger.error("Sleep failed: %s", e)
        return False

def lock_screen() -> bool:
    """Lock the screen."""
    try:
        import subprocess
        subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], check=False)
        logger.info("Screen locked")
        return True
    except Exception as e:
        logger.error("Lock failed: %s", e)
        return False

def press_keys(keys: str) -> bool:
    """Press keyboard shortcut."""
    try:
        key_list = keys.lower().split('+')
        pyautogui.hotkey(*key_list)
        logger.info("Pressed keys: %s", keys)
        return True
    except Exception as e:
        logger.error("Key press failed: %s", e)
        return False

def minimize_window() -> bool:
    """Minimize active window."""
    try:
        pyautogui.hotkey('win', 'down')
        logger.info("Window minimized")
        return True
    except Exception as e:
        logger.error("Minimize failed: %s", e)
        return False

def maximize_window() -> bool:
    """Maximize active window."""
    try:
        pyautogui.hotkey('win', 'up')
        logger.info("Window maximized")
        return True
    except Exception as e:
        logger.error("Maximize failed: %s", e)
        return False

def restore_window() -> bool:
    """Restore window to normal size."""
    try:
        pyautogui.hotkey('win', 'down')
        logger.info("Window restored")
        return True
    except Exception as e:
        logger.error("Restore failed: %s", e)
        return False

def type_text(text: str) -> bool:
    """Type text using clipboard (faster than pyautogui)."""
    try:
        pyperclip.copy(text)
        pyautogui.hotkey('ctrl', 'v')
        logger.info("Typed text: %s...", text[:50])
        return True
    except Exception as e:
        logger.error("Type text failed: %s", e)
        return False

def delete_file(filepath: str) -> bool:
    """Safely delete file to trash."""
    try:
        filepath = filepath.replace('\\\\', '\\')
        filepath = os.path.normpath(filepath)
        
        if not os.path.exists(filepath):
            logger.error("File not found: %s", filepath)
            return False
        
        send2trash(filepath)
        logger.info("Deleted file: %s", filepath)
        return True
    except Exception as e:
        logger.error("Delete failed: %s", e)
        return False

def create_file(params: dict) -> bool:
    """Create a new file."""
    try:
        name = params.get('name', 'newfile.txt')
        content = params.get('content', '')
        
        # Extract extension if present
        has_ext = '.' in os.path.basename(name)
        if not has_ext:
            name += '.txt'
        
        # Handle folder references
        if 'picture' in name.lower() or 'document' in name.lower() or 'download' in name.lower():
            basename = os.path.basename(name)
            if 'picture' in name.lower():
                name = os.path.join(os.path.expanduser('~\\Pictures'), basename)
            elif 'document' in name.lower():
                name = os.path.join(os.path.expanduser('~\\Documents'), basename)
            elif 'download' in name.lower():
                name = os.path.join(os.path.expanduser('~\\Downloads'), basename)
        elif not os.path.isabs(name):
            name = os.path.join(os.path.expanduser('~\\Desktop'), name)
        
        # Create empty file
        with open(name, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info("Created file: %s", name)
        return name
    except Exception as e:
        logger.error("Create file failed: %s", e)
        return False

def rename_file(params: dict) -> bool:
    """Rename a file."""
    try:
        old = params.get('old', '')
        new = params.get('new', '')
        
        if not os.path.exists(old):
            logger.error("File not found: %s", old)
            return False
        
        new_path = os.path.join(os.path.dirname(old), new)
        os.rename(old, new_path)
        logger.info("Renamed %s to %s", old, new)
        return True
    except Exception as e:
        logger.error("Rename failed: %s", e)
        return False

def copy_file(params: dict) -> bool:
    """Copy a file."""
    try:
        import shutil
        source = params.get('source', '')
        dest = params.get('dest', '')
        
        if not os.path.exists(source):
            logger.error("Source not found: %s", source)
            return False
        
        if os.path.isdir(dest):
            dest = os.path.join(dest, os.path.basename(source))
        
        shutil.copy2(source, dest)
        logger.info("Copied %s to %s", source, dest)
        return True
    except Exception as e:
        logger.error("Copy failed: %s", e)
        return False

def move_file(params: dict) -> bool:
    """Move a file."""
    try:
        import shutil
        source = params.get('source', '')
        dest = params.get('dest', '')
        
        # If source is relative, check Desktop first
        if not os.path.isabs(source):
            desktop_path = os.path.join(os.path.expanduser('~\\Desktop'), source)
            if os.path.exists(desktop_path):
                source = desktop_path
        
        if not os.path.exists(source):
            logger.error("Source not found: %s", source)
            return False
        
        if 'document' in dest.lower():
            dest = os.path.expanduser('~\\Documents')
        elif 'desktop' in dest.lower():
            dest = os.path.expanduser('~\\Desktop')
        elif 'download' in dest.lower():
            dest = os.path.expanduser('~\\Downloads')
        elif 'picture' in dest.lower():
            dest = os.path.expanduser('~\\Pictures')
        
        if os.path.isdir(dest):
            dest = os.path.join(dest, os.path.basename(source))
        
        shutil.move(source, dest)
        logger.info("Moved %s to %s", source, dest)
        return True
    except Exception as e:
        logger.error("Move failed: %s", e)
        return False

def search_files(query: str, search_path: str = None) -> bool:
    """Search for files in Windows."""
    try:
        import subprocess
        from modules.speak import speak
        
        # Extract first word from query for simpler search
        search_term = query.split()[0] if query else query
        
        # Search in common locations
        if not search_path:
            search_paths = [
                os.path.expanduser("~\\Documents"),
                os.path.expanduser("~\\Downloads"),
                os.path.expanduser("~\\Desktop"),
                "Z:\\"
            ]
        else:
            search_paths = [search_path]
        
        all_files = []
        for path in search_paths:
            if not os.path.exists(path):
                continue
                
            result = subprocess.run(
                ["powershell", "-Command", 
                 f"Get-ChildItem -Path '{path}' -Recurse -Filter '*{search_term}*' -ErrorAction SilentlyContinue | Select-Object -First 5 FullName"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.stdout.strip():
                files = [f.strip() for f in result.stdout.strip().split('\n') if f.strip()]
                all_files.extend(files)
        
        if all_files:
            logger.info("Found files: %s", all_files[:5])
            speak(f"Found {len(all_files)} files matching {search_term}")
            return True
        else:
            logger.info("No files found for: %s", search_term)
            speak("No files found")
            return False
    except Exception as e:
        logger.error("File search failed: %s", e)
        return False

def uninstall_app(name: str) -> bool:
    """Uninstall application using Windows uninstaller."""
    try:
        import subprocess
        # Use Windows uninstaller
        result = subprocess.run(
            ["powershell", "-Command", 
             f"Get-Package -Name '*{name}*' | Uninstall-Package -Force"],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            logger.info("Uninstalled app: %s", name)
            return True
        else:
            logger.error("Uninstall failed: %s", result.stderr)
            return False
    except Exception as e:
        logger.error("Failed to uninstall %s: %s", name, e)
        return False

async def play_music_async(song: str) -> bool:
    """Play music via YouTube using Playwright."""
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            page = await browser.new_page()
            
            search_url = f"https://www.youtube.com/results?search_query={song.replace(' ', '+')}"
            await page.goto(search_url)
            
            await page.wait_for_selector('a#video-title', timeout=5000)
            await page.click('a#video-title')
            
            logger.info(f"Playing: {song}")
            await asyncio.sleep(2)
            
            return True
    except Exception as e:
        logger.error(f"Music playback failed: {e}")
        return False

def play_music(song: str) -> bool:
    """Synchronous wrapper for play_music_async."""
    loop = None
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(play_music_async(song))
        return result
    except Exception as e:
        logger.error("Music wrapper failed: %s", e)
        return False
    finally:
        if loop:
            loop.close()

async def search_web_async(query: str) -> bool:
    """Open browser and search."""
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=False,
                args=['--disable-blink-features=AutomationControlled']
            )
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            page = await context.new_page()
            await page.goto(f"https://www.google.com/search?q={query.replace(' ', '+')}")
            logger.info(f"Searched: {query}")
            await asyncio.sleep(3)
            return True
    except Exception as e:
        logger.error(f"Web search failed: {e}")
        return False

def search_web(query: str) -> bool:
    """Synchronous wrapper for search_web_async."""
    loop = None
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(search_web_async(query))
        return result
    except Exception as e:
        logger.error("Search wrapper failed: %s", e)
        return False
    finally:
        if loop:
            loop.close()
