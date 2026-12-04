# ORION — project context

## Purpose

Persistent project context for work with Codex. This file separates inspected repository state, historically reported results, plans, and long-term vision.

## Earlier V0.2 baseline — inspected statically on 2026-10-08

- Repository location: `E:\ORION`; current branch observed: `main`; working tree was clean at inspection.
- Runtime: Python 3.11.9 is recorded in the V0.2 documentation; this session did not verify the installed interpreter.
- Application entry point: `main.py`, a terminal loop with keyboard input by default and a voice mode toggle.
- Local AI: `core/ai.py` calls Ollama at `http://localhost:11434/api/chat`, streams responses, and selects `gemma3:4b`.
- Conversation memory: `core/memory.py` loads and saves `memory.json`, retaining the latest 40 messages.
- User profile: `core/profile.py` persists `profile.json`; `core/commands.py` supports explicit `memoreaza key = value` updates.
- Local commands/calculator: `core/commands.py` handles greetings, date/time, help, identity and arithmetic through a restricted AST/operator set.
- Speech input: `whisper/voice_input.py` uses faster-whisper's `small` model on CPU/int8 and requests Romanian transcription.
- Speech output: `voice/voice.py` exists; the V0.2 documents identify Piper with the Romanian `ro_RO-lili-high` voice. Voice output source was not inspected in detail in this pass.
- Local assets include `voice/models/` and `models/`; large model files and their exact runtime configuration were not validated.

This is static inspection, not an execution test. The repository contains V0.1 and V0.2 PDF documentation. The V0.2 documents report successful tests for commands, calculator, persistence, AI context, Whisper, Piper, the full voice loop, and switching back to keyboard. Those historical results are reported, not rerun here. The docs also report high voice latency (roughly 30–60 seconds of processing plus 10–15 seconds for synthesis in a final test).

## Current V0.4.2 implementation — inspected and tested on 2026-10-22

- Repository location: `D:\ORION`; the inspected branch was `main` and the working tree was clean before V0.4.2 changes.
- `main.py` delegates local requests to `core/commands.py`; unrecognized requests continue to the existing AI path. There is no separate Tool Router module.
- App Control remains in `core/app_control.py`, with its registry in `config/app_registry.json`.
- Web Search and news search are implemented in `core/web_search.py`; weather requests are implemented in `core/weather.py` and dispatched from `core/commands.py`.
- V0.4.2 File Control in `core/file_control.py` supports directory listing, recursive name search, UTF-8 text reading/appending, new file/directory creation, text replacement with confirmation, file/directory copy, move and rename, plus confirmed deletion. Text operations are capped at 1 MB by default.
- `config/file_access.json` accepts multiple absolute roots and initially allows only `D:\ORION\date_utilizator`. It also configures recursive entry/byte limits, confirmation expiry (120 seconds by default), and whether permanent deletion is enabled (false by default).
- Mutations validate sources and destinations separately, reject `..`, links/reparse points and ambiguous relative paths, and block mutations inside the ORION repository except its dedicated `date_utilizator` data directory. Copy/move destinations must not already exist.
- Delete previews show the canonical target and recursive file/subdirectory counts. The executor requires a matching single-use phrase with a random code; authorization expires and is invalidated if the target snapshot changes. Normal deletion requests the Windows Recycle Bin and has no permanent-delete fallback. Permanent deletion has a separate phrase and is blocked unless `allow_permanent_delete` is explicitly enabled.
- `Documentatie/FILE_CONTROL_TESTE_MANUALE.md` lists verified Romanian commands, expected responses, startup and test commands. Opening folders in Explorer is not implemented. Manual verification of Windows Recycle Bin behavior and voice transcription of exact confirmation phrases remains outstanding.
- The full automated unittest suite ran on 2026-10-22: 70 tests passed out of 71 discovered, and 1 symlink-creation test was skipped because the environment did not permit creating a symlink. Reparse-point refusal is covered through simulated reparse points. Web Search/weather compatibility tests use mocked providers; live network behavior was not tested.

This describes inspected code and the test run above, not a live user workflow. Path checks reduce traversal and reparse-point exposure; they do not provide an operating-system handle-based guarantee against a hostile concurrent filesystem change.

## Architecture direction

Keep the existing modules separable: `main.py` orchestrates; `core/` contains AI, commands, memory, and profile; `whisper/` handles speech input; `voice/` handles speech output. Tool routing and an agent system are future architectural directions, not capabilities verified in the current repository. Add abstractions when a concrete feature needs them.

## Long-term vision

ORION is a personal generalist AI inspired by JARVIS, FRIDAY, and EDITH. The direction is to make it progressively more capable, useful, personal, autonomous, and independent. The horizon discussed is 5–10 years, without a fixed endpoint or deadline. Each useful intermediate version counts as progress; the roadmap is a flexible compass rather than a promise.

## Work with these records

- `ORION_CONTEXT.md`: current state and vision.
- `ROADMAP.md`: planned work and its status.
- `CHANGELOG.md`: completed changes only.
- `DECISIONS.md`: accepted choices and their rationale.

Label facts by evidence and date. Do not present plans or historical test reports as newly verified results.

## V0.5 Core Foundation — static implementation snapshot, 2026-11-20

- The user selected V0.5.0 AI Backend System, V0.5.1 Unified Tool System, V0.5.2 Permission & Security System, V0.5.3 Memory Interface, and V0.5.4 Agent Orchestrator.
- ORION defines a provider-neutral synchronous `AIBackend` protocol and an Ollama HTTP adapter in `core/ai_backend.py`. `core/ai.py` keeps `ask_ai(user_input, memory=None, profile=None)` as a streaming generator. Defaults remain Ollama, `gemma3:4b`, `num_ctx=8192`, and `num_predict=2048`, now in `config/ai.json`.
- `core/tool_system.py`, `core/default_tools.py`, and `core/permission_system.py` define the ORION-owned structured tool boundary and approval policy. Agent calls are sequential and capped at five turns. Read-only allowlisted tools may run; app/file side effects require a one-time terminal `da` approval. Shell and arbitrary Python tools are denied. Replace/delete remain on existing File Control confirmation routes.
- `core/memory_interface.py` retains JSON conversation history and provides bounded Markdown fact storage/search. Explicit `memoreaza key = value` facts are mirrored to `D:\ORION\date_utilizator\ORION_Obsidian_Memory`; ordinary conversation is not automatically copied there. The folder is created only when a fact is saved.
- `main.py` routes only unhandled conversational input through the ORION agent loop. Deterministic commands, App Control, File Control, web/weather, profile, and voice paths remain in place.
- Evidence level: source changes were applied to `D:\ORION`; static Python syntax and JSON parsing succeeded on the staged source. Runtime behavior was not tested. The user instructed that ORION must not be started during this work. No OpenJarvis package was installed or imported, no model was downloaded, and no new Python dependency was added.

## V0.3.1 implementation — 2026-10-08

- Added `core/web_search.py`, which requests DuckDuckGo's public HTML results page using the existing `requests` dependency. No API key or package installation is needed.
- `core/commands.py` accepts explicit `cauta`, `caută`, `cauta pe internet`, `search`, and `web search` commands and displays up to five result titles, snippets, and source URLs.
- Python syntax parsing succeeded for the modified/new modules and `git diff --check` reported no whitespace errors.
- A live network search was not run. Provider availability, HTML parsing against current results, and end-to-end behavior remain unverified.
- This integration relies on a third-party HTML page, which can change or throttle requests.


## V0.6 - Current implementation snapshot (2026-11-26; runtime validation pending)

- V0.6 is a finishing release. ORION's OpenJarvis provider adapter and sample configuration were removed; Ollama remains configured. The separate OpenJarvis installation outside the ORION repository was not changed.
- `core/memory_interface.py` stores all new user/assistant messages in daily categorized Markdown notes, reads recent context from those notes, searches the complete Markdown vault, stores explicit facts in `Memories/`, and stores the profile in `Personal/Profile.md`.
- The one-time importer was run against current data: 200 legacy messages and a 4-field profile are in the vault, and `.orion-legacy-imported` prevents future reads. Both JSON originals remain untouched and `memory.json` remains protected in File Control.
- Categories are assigned with Romanian keyword rules; misclassified daily notes can be moved in Obsidian. The migration action was executed and the vault reports 200 recent messages and four profile fields. Static syntax/config checks passed; ORION itself and new-turn end-to-end behavior were not manually validated.

## V0.6+ follow-up from user session (2026-12-04)

- The user confirmed normal Ollama conversation and local version lookup after disabling agent tool schemas for `gemma3:4b`.
- The supplied session used a multiword fact key that the local parser does not accept. The natural-language AI reply sounded successful, but it does not confirm that an Obsidian fact was saved; explicit saving/retrieval, cross-restart persistence, and profile updates remain unverified.
- Whisper transcribed Romanian speech, Piper spoke responses, and `mod tastatura` returned to keyboard. The transcript showed likely ASR misrecognitions and interleaved Piper console text.
- `Caută pe Spotify Imagine Dragons` did not enter the Spotify handler in that session and was summarized as web results. Spotify route/playback still need manual verification.
- Agent tool calls remain config-gated and disabled by default; `gemma3:4b` rejects tool schemas.
- The V0.6+ follow-up accepts `Caută pe Spotify [artist/titlu]`, suppresses Piper sentence announcements during streamed terminal output, and instructs the model to describe actual capabilities and preserve source URLs. These changes have not been runtime-tested.
