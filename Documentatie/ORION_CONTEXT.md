# ORION — project context

## Purpose

Persistent project context for work with Codex. This file separates inspected repository state, historically reported results, plans, and long-term vision.

## V0.2 baseline — inspected statically on 2026-10-08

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

## V0.3.1 implementation — 2026-10-08

- Added `core/web_search.py`, which requests DuckDuckGo's public HTML results page using the existing `requests` dependency. No API key or package installation is needed.
- `core/commands.py` accepts explicit `cauta`, `caută`, `cauta pe internet`, `search`, and `web search` commands and displays up to five result titles, snippets, and source URLs.
- Python syntax parsing succeeded for the modified/new modules and `git diff --check` reported no whitespace errors.
- A live network search was not run. Provider availability, HTML parsing against current results, and end-to-end behavior remain unverified.
- This integration relies on a third-party HTML page, which can change or throttle requests.
