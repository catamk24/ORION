
# ORION – Personal AI Assistant

ORION is a modular personal AI assistant developed in Python, designed to combine local artificial intelligence, natural language interaction, and desktop automation.

## Features

- Local LLM integration using Ollama
- Conversational memory and user profiles
- Speech recognition using Faster-Whisper
- Text-to-speech using Piper
- Web search and weather information
- Windows application control
- Controlled file operations
- Automated tests

## Technologies

Python, Ollama, Local LLMs, Faster-Whisper, Piper TTS, Git

## Development Progress

| Version | Features |
|---------|----------|
| v0.1 | Core commands and basic interaction |
| v0.2 | Local AI, memory, profiles and voice |
| v0.3 | Internet access, weather and project state |
| v0.4.1 | Windows application control |
| v0.4.2 | File control and safety mechanisms |
| v0.5.0–v0.5.4 | Provider-neutral AI backend, structured tools, permissions, Obsidian Markdown memory, and a bounded agent loop |

Version 0.5.4 implementation is pending runtime and manual validation. ORION was not started during this work.

## V0.5 architecture

- ORION follows the modular separation used by OpenJarvis: model configuration/backend, agent orchestration, structured tools, and memory have distinct ORION-owned interfaces.
- Ollama remains the configured backend behind `core/ai_backend.py`; `core/ai.py` preserves streamed responses and the existing `ask_ai` API.
- OpenJarvis is an architectural reference only; it is not installed or imported as a runtime dependency. ORION retains its own identity, permission policy, and decision flow.
- Agent tool calls use a small allowlist and run sequentially. App Control and file mutations require a one-time terminal approval when initiated by the agent; direct commands and File Control's confirmation rules remain available.
- Long-term facts are written only after the explicit `memoreaza key = value` command. Relevant Markdown notes in `D:\ORION\date_utilizator\ORION_Obsidian_Memory` are retrieved as context; ordinary conversation history remains in the existing JSON memory.
- Voice input now records a 30-second window per utterance instead of stopping at 5 seconds. No shell or Python execution tool is available to the agent.

## V0.6 implementation snapshot — 2026-11-21 (pending manual validation)

- Optional OpenJarvis SSE provider bridge: select it only with `ORION_AI_CONFIG=D:\ORION\config\ai.openjarvis.example.json` after starting the isolated service at `D:\AI projects\2026-11-21\orion-openjarvis\Start-OpenJarvis.ps1`. The model/service must already be available through Ollama at `127.0.0.1:11434`; the existing `config\ai.json` stays on Ollama.
- In `/voice`, capture uses speech activity and a short silence cutoff; response sentences are queued to Piper as model output arrives. This is not a verified real-time latency claim.
- Future conversations append as plaintext to `date_utilizator\ORION_Obsidian_Memory\Conversations\YYYY-MM-DD.md`; explicit facts are in `Memories/`. Existing `memory.json` was retained.
- Recognized example: `ORION deschide Spotify și pornește melodia [titlu]`. ORION opens a Spotify search and tells you to choose the result; automatic track selection/playback is not implemented.
- Manual checklist: `voice\VOICE_TESTE_MANUALE.md`. Voice-mode agent actions that need approval fail closed; approve them from keyboard mode.
- Not validated: microphone capture, first-run Whisper model download, Piper playback, Spotify URI handling, Obsidian write/search and end-to-end OpenJarvis inference. No local inference service/model was active during implementation.

## Start ORION manually

In PowerShell:

```powershell
Set-Location D:\ORION
.\.venv\Scripts\python.exe .\main.py
```

ORION was deliberately not started during implementation.

## Project Goals

The long-term goal is to develop an extensible AI assistant capable of natural interaction, integration with external services, and controlled automation across multiple devices.

## Author

Cătălin-Alexandru Gyaraki

Robotics Graduate | Master's Student in Robotics and Artificial Intelligence

Politehnica University of Timișoara
