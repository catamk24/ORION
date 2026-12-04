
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
| v0.6.0 | Obsidian-primary memory, local command routing, Gemma-compatible chat, and voice interaction |

V0.5 remains subject to the historical validation notes in the roadmap. The user manually exercised ordinary Ollama conversation, local version lookup, and the Whisper/Piper voice loop for the current V0.6 code. The attempted explicit fact command used unsupported multiword syntax, so fact saving/retrieval is not yet confirmed; restart persistence, profile updates, and Spotify search also need validation.

Documentation: [V0.6](Documentatie/ORION_V0.6_Documentatie.md) | [manual verification guide](Documentatie/V060_TESTE_MANUALE.md).

## Conversație AI și apeluri de unelte

Implicit, ORION trimite conversațiile către Ollama fără definițiile uneltelor agentului, pentru compatibilitate cu modelul configurat `gemma3:4b`. Comenzile locale rămân active. Întrebările `Ce versiune are ORION?`, `Care este versiunea ORION?` și `Ce versiune are proiectul?` citesc versiunea din `project_state.json`.

Apelurile agentului pot fi activate explicit prin setarea `agent_tools_enabled` din `config/ai.json`. Activeaz-o numai dacă modelul configurat acceptă unelte; `gemma3:4b` instalat în configurația curentă nu le acceptă.

Manual: `Ce versiune are ORION?` trebuie să răspundă local `Versiunea curentă este V0.6.0.`; `Salut, spune-mi pe scurt ce poți face.` trebuie să primească un răspuns Ollama fără eroarea HTTP 400. Pentru Spotify, `Caută pe Spotify Imagine Dragons` trebuie să deschidă căutarea Spotify și să ceară selectarea manuală; nu pornește redarea. Pentru voce, testează `/voice`, spune o propoziție, apoi `mod tastatura`; verifică transcrierea, răspunsul vorbit și ieșirea textului fără suprapunere.

## Current architecture

- ORION keeps AI backend, agent orchestration, structured tools, permissions, and memory in separate ORION modules. No OpenJarvis integration is included in V0.6.
- Ollama remains the configured backend behind `core/ai_backend.py`; `core/ai.py` preserves streamed responses and the existing `ask_ai` API.
- Agent tool calls are gated by `agent_tools_enabled` and disabled by default because the configured `gemma3:4b` model rejects tool schemas. If enabled with a compatible model, the existing allowlist, sequential execution, and per-action approvals apply.
- Obsidian is the permanent primary memory. Each user and ORION message is saved automatically in a daily Markdown note under `Conversations/conversations`, `Conversations/projects`, or `Conversations/personal`; explicit facts go under `Memories/`, and the profile is stored in `Personal/Profile.md`.
- Recent context and memory search are loaded from the vault. `memory.json` and `profile.json` are imported once if present, then kept untouched as legacy backups; ORION does not read or update them after the import marker is written.
- Voice input uses silence detection with a 25-second maximum utterance; Piper speaks streamed responses by sentence. Arbitrary shell and Python execution tools are not provided.

## V0.6 finishing scope - implementation status

- The V0.6 work focuses on cleanup, preserving modular Python files, and making Obsidian the permanent memory. OpenJarvis is out of scope and its ORION adapter/configuration are removed; Ollama remains the configured provider.
- Conversations are saved automatically into categorized daily Markdown notes. Categories use simple Romanian keyword rules, so review or move a note in Obsidian if a topic was filed incorrectly.
- Explicit facts and the user profile are stored separately in the vault. Legacy JSON history/profile files are imported once when ORION first opens the vault and remain as untouched backups.
- The user has manually exercised Whisper/Piper input/output and keyboard fallback. Cross-restart memory/profile checks and Spotify search still need validation. Spotify opens a search but does not select or play a track.

## Start ORION manually

In PowerShell:

```powershell
Set-Location D:\ORION
.\.venv\Scripts\python.exe .\main.py
```

The user environment launches ORION from its existing `.venv` setup; the PowerShell command above is an optional manual fallback.

## Project Goals

The long-term goal is to develop an extensible AI assistant capable of natural interaction, integration with external services, and controlled automation across multiple devices.

## Author

Cătălin-Alexandru Gyaraki

Robotics Graduate | Master's Student in Robotics and Artificial Intelligence

Politehnica University of Timișoara
