# ORION roadmap

This is a flexible direction, without a fixed final goal or end date.

## Completed baseline

- [x] V0.1 — documented as delivered; about 8–10 hours. Terminal core, local commands, Ollama handoff, and error handling.
- [x] V0.2 — documented as functionally complete; about 16 hours. Gemma 3 4B through Ollama, streaming, persistent memory/profile, calculator, Whisper input, Piper output, and keyboard/voice switching.
- [x] V0.3.1 — Web Search: explicit search commands, up to five result snippets and links, using DuckDuckGo HTML without an API key or added package. Static inspection completed; live search still needs to be tested in the project environment.
- [x] V0.4.1 — App Control: configurable application registry, Romanian names and aliases, Windows app launch/check/normal close, duplicate prevention, UWP window handling, protected-process checks, and local command integration. Automated tests passed; the user confirmed the principal Notepad and Calculator flows on the project system.
- [x] V0.4.2 — File Control: list and search names, read UTF-8 text, create files/directories, append text, replace existing text after confirmation, copy/move/rename without replacing existing destinations, and delete only after exact executor-validated confirmation. Configured roots remain deny-by-default; permanent deletion is disabled by default. Automated tests cover module and command integration; one symlink test was skipped because the environment disallowed symlink creation. Manual Windows Recycle Bin/voice validation remains for the user.

## Current status

V0.5 is selected as the next development stage. The implementation is recorded as pending runtime/manual validation; ORION was not started for this work. Existing weather and Web Search/news routes remain in `core/commands.py` and still require their normal provider checks.

## V0.5 — Core Foundation

- [x] V0.5.0 — AI Backend System: ORION-owned `AIBackend` protocol, Ollama adapter, local JSON configuration, and streaming compatibility.
- [x] V0.5.1 — Unified Tool System: structured registry, schemas, argument validation, guarded executor, and adapters to existing ORION capabilities.
- [x] V0.5.2 — Permission & Security System: read-only allowlist, fail-closed approvals per agent action, no shell/Python execution, existing App/File Control safeguards retained.
- [x] V0.5.3 — Memory Interface: JSON conversation store remains compatible; explicit profile facts are mirrored to a dedicated Markdown vault that Obsidian can open.
- [x] V0.5.4 — Agent Orchestrator: sequential multi-turn tool loop with five-turn limit, provider stream preservation, and per-call permission checks.

All V0.5 entries above describe code present in the implementation snapshot. On 2026-11-21, OpenJarvis upstream was installed in an isolated D: workspace with its desktop and speech extras; ORION gained an optional OpenJarvis HTTP streaming adapter while retaining Ollama as its existing default. New voice work adds silence-ended utterances and concurrent sentence speech. Obsidian now receives future conversation transcripts and remains ORION's durable Markdown memory. These changes are implemented but pending manual validation. No inference service was active and no model was downloaded in this session.

## V0.6 — OpenJarvis bridge and voice-first interaction (pending manual validation)

- [x] Isolated OpenJarvis source/runtime and runtime data on D:; launcher binds its API to loopback.
- [x] Optional ORION OpenJarvis provider configuration and OpenAI-compatible SSE/tool-call adapter; existing Ollama configuration remains the default.
- [x] Voice activity capture ends after a short silence; generated ORION sentences can be spoken while the model continues generating.
- [x] New conversation turns append to daily Obsidian Markdown transcripts; explicit facts remain in `Memories/` and both folders are searched.
- [x] Narrow Spotify search command opens a title search and reports that the user must select the result; actual playback is not implemented or verified.
- [ ] Manual microphone, Piper, Obsidian, Spotify URI and end-to-end streaming checks.
- [ ] Start/configure a local inference server and select an available model before using the optional OpenJarvis bridge.

## Longer-term directions (unordered, optional)

- Extend the tool system and introduce routing when useful.
- Consider an agent system when concrete workflows justify it.
- Improve memory and personalization incrementally.
- Explore multimodal interaction and, much later, physical-world interfaces if useful and feasible.
- Reassess local models and components as technology and hardware change.

These are possibilities, not commitments or claims about existing features. Reorder, revise, or drop them as the project evolves.
