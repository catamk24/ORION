# ORION roadmap

This is a flexible direction, without a fixed final goal or end date.

## Completed baseline

- [x] V0.1 — documented as delivered; about 8–10 hours. Terminal core, local commands, Ollama handoff, and error handling.
- [x] V0.2 — documented as functionally complete; about 16 hours. Gemma 3 4B through Ollama, streaming, persistent memory/profile, calculator, Whisper input, Piper output, and keyboard/voice switching.
- [x] V0.3.1 — Web Search: explicit search commands, up to five result snippets and links, using DuckDuckGo HTML without an API key or added package. Static inspection completed; live search still needs to be tested in the project environment.
- [x] V0.4.1 — App Control: configurable application registry, Romanian names and aliases, Windows app launch/check/normal close, duplicate prevention, UWP window handling, protected-process checks, and local command integration. Automated tests passed; the user confirmed the principal Notepad and Calculator flows on the project system.
- [x] V0.4.2 — File Control: list and search names, read UTF-8 text, create files/directories, append text, replace existing text after confirmation, copy/move/rename without replacing existing destinations, and delete only after exact executor-validated confirmation. Configured roots remain deny-by-default; permanent deletion is disabled by default. Automated tests cover module and command integration; one symlink test was skipped because the environment disallowed symlink creation. Manual Windows Recycle Bin/voice validation remains for the user.

## Current status

The next version is not selected. Weather lookup and Web Search/news search are present in code and routed through `core/commands.py`; live provider behavior should be validated separately. The roadmap remains flexible.

## Longer-term directions (unordered, optional)

- Extend the tool system and introduce routing when useful.
- Consider an agent system when concrete workflows justify it.
- Improve memory and personalization incrementally.
- Explore multimodal interaction and, much later, physical-world interfaces if useful and feasible.
- Reassess local models and components as technology and hardware change.

These are possibilities, not commitments or claims about existing features. Reorder, revise, or drop them as the project evolves.
