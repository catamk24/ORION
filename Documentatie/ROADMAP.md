# ORION roadmap

This is a flexible direction, without a fixed final goal or end date.

## Completed baseline

- [x] V0.1 — documented as delivered; about 8–10 hours. Terminal core, local commands, Ollama handoff, and error handling.
- [x] V0.2 — documented as functionally complete; about 16 hours. Gemma 3 4B through Ollama, streaming, persistent memory/profile, calculator, Whisper input, Piper output, and keyboard/voice switching.
- [x] V0.3.1 — Web Search: explicit search commands, up to five result snippets and links, using DuckDuckGo HTML without an API key or added package. Static inspection completed; live search still needs to be tested in the project environment.
- [x] V0.4.1 — App Control: configurable application registry, Romanian names and aliases, Windows app launch/check/normal close, duplicate prevention, UWP window handling, protected-process checks, and local command integration. Automated tests passed; the user confirmed the principal Notepad and Calculator flows on the project system.
- [x] V0.4.2 — File Control: list and search names, read UTF-8 text, create files/directories, append text, replace existing text after confirmation, copy/move/rename without replacing existing destinations, and delete only after exact executor-validated confirmation. Configured roots remain deny-by-default; permanent deletion is disabled by default. Automated tests cover module and command integration; one symlink test was skipped because the environment disallowed symlink creation. Manual Windows Recycle Bin/voice validation remains for the user.

## Current status

V0.5 is present in the implementation snapshot; its runtime/manual validation status is recorded below. V0.6 is now a finishing and cleanup release. OpenJarvis integration is explicitly out of scope.

## V0.5 — Core Foundation

- [x] V0.5.0 — AI Backend System: ORION-owned `AIBackend` protocol, Ollama adapter, local JSON configuration, and streaming compatibility.
- [x] V0.5.1 — Unified Tool System: structured registry, schemas, argument validation, guarded executor, and adapters to existing ORION capabilities.
- [x] V0.5.2 — Permission & Security System: read-only allowlist, fail-closed approvals per agent action, no shell/Python execution, existing App/File Control safeguards retained.
- [x] V0.5.3 — Memory Interface: JSON conversation store remains compatible; explicit profile facts are mirrored to a dedicated Markdown vault that Obsidian can open.
- [x] V0.5.4 — Agent Orchestrator: sequential multi-turn tool loop with five-turn limit, provider stream preservation, and per-call permission checks.

All V0.5 entries above describe implementation recorded in the repository; runtime validation remains separate.

## V0.6 - Finishing, code cleanup, and Obsidian memory

- [x] Keep the project modular; reduce duplication in the memory/profile layer without combining the project into one Python file.
- [x] Remove the ORION OpenJarvis provider bridge and example configuration from this release; Ollama remains the configured backend.
- [x] Save each user and ORION message automatically to categorized daily Markdown notes in the Obsidian vault.
- [x] Load recent conversation context, search memory notes, and store explicit facts/profile data from Obsidian.
- [x] Import existing `memory.json` and `profile.json` once on first vault initialization; retain both files untouched as backups and do not use them afterward.
- [x] Import the current 200-message history and 4-field profile into the vault once; preserve the JSON files and create the import marker.
- [x] User manually validated normal Ollama conversation, the local version response, explicit Obsidian fact saving/retrieval in one session, Whisper transcription, Piper speech, and switching back to keyboard (2026-12-04).
- [ ] Validate Obsidian writes and retrieval across an ORION restart, category placement, and profile updates.
- [ ] Validate the `Caută pe Spotify Imagine Dragons` route; Spotify playback remains unimplemented.
- [ ] Review Romanian transcription accuracy in varied speaking conditions; the supplied session contained likely misrecognitions (`Nu-mi duc!`, `E total regular`).

Categories are assigned by lightweight Romanian keyword rules with ordinary conversation as the fallback. A user may move or edit a note in Obsidian if the automatic category is inaccurate.

## Longer-term directions (unordered, optional)

- Extend the tool system and introduce routing when useful.
- Consider an agent system when concrete workflows justify it.
- Improve memory and personalization incrementally.
- Explore multimodal interaction and, much later, physical-world interfaces if useful and feasible.
- Reassess local models and components as technology and hardware change.

These are possibilities, not commitments or claims about existing features. Reorder, revise, or drop them as the project evolves.
