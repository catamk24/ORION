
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

V0.5 remains subject to the historical validation notes in the roadmap. The user manually exercised ordinary Ollama conversation, local version lookup, Obsidian fact save/retrieval, and the Whisper/Piper voice loop for the current V0.6 code. Persistence across restart, profile updates, and Spotify search still need separate validation.

## Conversație AI și apeluri de unelte

Implicit, ORION trimite conversațiile către Ollama fără definițiile uneltelor agentului, pentru compatibilitate cu modelul configurat `gemma3:4b`. Comenzile locale rămân active. Întrebările `Ce versiune are ORION?`, `Care este versiunea ORION?` și `Ce versiune are proiectul?` citesc versiunea din `project_state.json`.

Apelurile agentului pot fi activate explicit prin setarea `agent_tools_enabled` din `config/ai.json`. Activeaz-o numai dacă modelul configurat acceptă unelte; `gemma3:4b` instalat în configurația curentă nu le acceptă.

Manual: `Ce versiune are ORION?` trebuie să răspundă local `Versiunea curentă este V0.6.0.`; `Salut, spune-mi pe scurt ce poți face.` trebuie să primească un răspuns Ollama fără eroarea HTTP 400. Pentru Spotify, `Caută pe Spotify Imagine Dragons` trebuie să deschidă căutarea Spotify și să ceară selectarea manuală; nu pornește redarea. Pentru voce, testează `/voice`, spune o propoziție, apoi `mod tastatura`; verifică transcrierea, răspunsul vorbit și ieșirea textului fără suprapunere.

## Current architecture

- ORION keeps AI backend, agent orchestration, structured tools, permissions, and memory in separate ORION modules. No OpenJarvis integration is included in V0.6.
- Ollama remains the configured backend behind `core/ai_backend.py`; `core/ai.py` preserves streamed responses and the existing `ask_ai` API.
- Agent tool calls use a small allowlist and run sequentially. App Control and file mutations require a one-time terminal approval when initiated by the agent; direct commands and File Control's confirmation rules remain available.
- Obsidian is the permanent primary memory. Each user and ORION message is saved automatically in a daily Markdown note under `Conversations/conversations`, `Conversations/projects`, or `Conversations/personal`; explicit facts go under `Memories/`, and the profile is stored in `Personal/Profile.md`.
- Recent context and memory search are loaded from the vault. `memory.json` and `profile.json` are imported once if present, then kept untouched as legacy backups; ORION does not read or update them after the import marker is written.
- Voice input now records a 30-second window per utterance instead of stopping at 5 seconds. No shell or Python execution tool is available to the agent.

## V0.6 finishing scope - implementation status

- The V0.6 work focuses on cleanup, preserving modular Python files, and making Obsidian the permanent memory. OpenJarvis is out of scope and its ORION adapter/configuration are removed; Ollama remains the configured provider.
- Conversations are saved automatically into categorized daily Markdown notes. Categories use simple Romanian keyword rules, so review or move a note in Obsidian if a topic was filed incorrectly.
- Explicit facts and the user profile are stored separately in the vault. Legacy JSON history/profile files are imported once when ORION first opens the vault and remain as untouched backups.
- Voice silence detection, Piper streaming, and Spotify search remain features from the previous snapshot; they still require manual validation. Spotify only opens a search and does not select or play a track.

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
