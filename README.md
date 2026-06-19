# Alt_F4_Jarvis - Low-Latency Voice Assistant

Production-ready voice assistant built for speed, crash resistance, and clean architecture.

## Stack

- **Brain**: Gemini 2.0 Flash Experimental
- **Ears (STT)**: Groq Whisper V3
- **Voice (TTS)**: Deepgram Aura (<250ms latency)
- **Wake Word**: OpenWakeWord (local)
- **Automation**: AppOpener, Playwright, Pycaw, Psutil, PyAutoGUI
- **Vision**: Pillow, OpenCV

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
playwright install chromium
```

2. Configure API keys in `.env`:
```
GROQ_API_KEY=your_key_here
DEEPGRAM_API_KEY=your_key_here
GEMINI_API_KEY=your_key_here
```

3. Run:
```bash
python main.py
```

## Available Commands

- "Set volume to 50"
- "Open Chrome"
- "Play [song name]"
- "Search for [query]"
- "System health"
- "Take a screenshot"
- "Start sentry mode"
- "Type [text]"

## Architecture

1. **Listen**: Wake word detection → Audio recording
2. **Think**: Groq transcription → Gemini JSON parsing
3. **Route**: Command dispatcher
4. **Act**: Execute function
5. **Speak**: Deepgram confirmation (optional)

## Error Handling

All modules include try-catch blocks to prevent crashes. Internet failures are logged but don't stop the main loop.
