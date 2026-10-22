# Changelog ORION

Records completed work. Plans belong in `ROADMAP.md`.

## 2026-10-22 — Deterministic App Control capability answer

- The recognized general capability questions now receive a factual local answer rather than falling through to Gemma. The answer explains registry limits, normal closure and save dialogs, and explicitly states that no action was executed.
- This supersedes the AI fallback described below for those recognized questions. Regression tests check a non-empty local response and no calls to the app executors or AI; specific commands and unknown-target refusals remain covered.

## 2026-10-22 — App Control capability-question routing

- General Romanian capability questions such as `Poți să deschizi și să închizi aplicații pe calculatorul meu?` now return to the existing AI-dialog path instead of treating the rest of the sentence as an application name.
- Specific polite requests still execute locally; unknown application names and file paths still receive the local registry refusal.
- All 36 automated tests passed. New regression cases exercise `process_command`, including accented/unaccented questions, specific open/close requests, and unknown targets. Live Gemma responses after this routing correction remain to be checked by the user.

## 2026-10-22 — Calculator background-window correction

- Exclude DWM-cloaked windows from classic and UWP window discovery. A failed DWM query is reported as an error rather than interpreted as an absent window.
- Added the optional boolean `allow_background_launch`, enabled only for Calculator. Its configured `calc.exe` launcher can be called when a process remains without a displayed window; a displayed window still prevents a duplicate launch.
- Close verification also recognizes windows that become hidden or cloaked, and checks all selected windows before reporting closure.
- All 33 automated tests passed, including simulated classic/UWP enumeration, cloak flags, background launch, DWM failure, and closure with a surviving window handle. The user subsequently confirmed Calculator appears, avoids duplicate launch, closes, and reopens on the project system.

## 2026-10-22 — V0.4.1 App Control hardening

- Added accent-insensitive alias matching, registry checks for ambiguous aliases, unsafe executable strings, and protected Windows process names.
- Opening a configured app checks for an existing visible window and avoids launching duplicates when its process is already running in the background. Launches keep `shell=False` and report that a launch request was sent.
- Closing uses `WM_CLOSE`, returns `closed`, `pending`, `not_running`, or `error`, and confirms closure from the target window handle. Pending responses cover background processes and windows that remain open after a save prompt or cancellation.
- Process access failures return an error for open, close, and running-state checks instead of being reported as a confirmed negative state.
- Broadened Romanian command forms and clarified Gemma's instructions for the existing local App Control executor.
- Added automated App Control tests and a separate Windows 10 manual checklist. All 36 automated tests passed. The user manually confirmed Notepad save-prompt cancellation, Calculator open/duplicate-prevention/close/reopen, unknown-app refusal, not-running status, and accurate capability answers. The positive Save path was not separately exercised.

## 2026-10-08 — V0.3.1 Web Search implementation

- Added a separate DuckDuckGo HTML search module using the existing `requests` dependency; no API key or new package is required.
- Added the explicit Romanian/English command forms `cauta ...`, `caută ...`, `cauta pe internet ...`, `search ...`, and `web search ...`.
- ORION displays up to five result titles, snippets, and destination links. Search/network errors are returned as user-facing messages.
- No runtime search test was run in this session. The source changes were inspected, but live provider availability and parsing still need a runtime check.

## Historical version notes (reported by project documents)

- V0.1: approximately 8–10 hours; terminal interface, local commands, Ollama connection, and error handling.
- V0.2: approximately 16 hours; local Gemma AI with streaming, persistent conversation memory and user profile, local calculator, and bidirectional voice interaction.
- The V0.2 documents report successful tests of these features, including the full voice loop and keyboard/microphone switching. These tests were not rerun during the 2026-10-08 inspection.
