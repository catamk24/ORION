# Changelog ORION

Records completed work. Plans belong in `ROADMAP.md`.

## 2026-10-08 — V0.3.1 Web Search implementation

- Added a separate DuckDuckGo HTML search module using the existing `requests` dependency; no API key or new package is required.
- Added the explicit Romanian/English command forms `cauta ...`, `caută ...`, `cauta pe internet ...`, `search ...`, and `web search ...`.
- ORION displays up to five result titles, snippets, and destination links. Search/network errors are returned as user-facing messages.
- No runtime search test was run in this session. The source changes were inspected, but live provider availability and parsing still need a runtime check.

## Historical version notes (reported by project documents)

- V0.1: approximately 8–10 hours; terminal interface, local commands, Ollama connection, and error handling.
- V0.2: approximately 16 hours; local Gemma AI with streaming, persistent conversation memory and user profile, local calculator, and bidirectional voice interaction.
- The V0.2 documents report successful tests of these features, including the full voice loop and keyboard/microphone switching. These tests were not rerun during the 2026-10-08 inspection.
