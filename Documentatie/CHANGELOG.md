## 2026-12-04 — V0.6+ conversație, Spotify și verificare vocală

- Conversațiile obișnuite folosesc Ollama fără definițiile uneltelor; `gemma3:4b` nu acceptă tool calling. Apelurile agentului rămân dezactivate implicit prin `agent_tools_enabled`.
- Adăugată rutarea locală pentru întrebările despre versiunea ORION.
- Logul utilizatorului confirmă conversația Ollama, versiunea locală, transcrierea Whisper, răspunsul Piper și revenirea la tastatură. Comanda de fapt folosită avea o cheie cu mai multe cuvinte, pe care parserul local nu o acceptă; răspunsul natural al modelului nu confirmă salvarea. Salvarea explicită, regăsirea după repornire și profilul rămân neverificate.
- Extinsă comanda Spotify pentru forma `Caută pe Spotify [artist/titlu]`; redarea rămâne manuală.
- Oprită imprimarea propozițiilor din firul Piper în timpul fluxului text, pentru a evita suprapunerea observată în transcript.
- Întărit promptul de capabilități și rezumarea căutării web: fără afirmații de „știri recente” pentru căutări generale, domeniul este folosit când lipsește sursa, iar URL-urile și relevanța trebuie păstrate.
- ORION nu a fost repornit după aceste modificări și nu au fost rulate teste automate; validarea manuală Spotify și testele de persistență rămân în așteptare.

# Changelog ORION

## 2026-11-26 - V0.6 memory and cleanup (runtime validation pending)

- Replaced ongoing JSON conversation/profile persistence with the configured Obsidian vault. Each exchange is archived as Markdown and the recent-context window is reconstructed from those notes.
- Added daily notes and category indexes for simple conversations, projects, and personal life; classification uses keyword rules and can be corrected in Obsidian.
- Ran the one-time importer against the current project data: 200 conversation messages and a 4-field profile were copied into the vault. The originals remain as backups; the marker prevents subsequent reads.
- Removed the ORION OpenJarvis backend adapter and sample configuration from V0.6. Ollama remains the configured provider.
- Reduced and simplified the memory/profile modules while keeping responsibilities separated.
- Static syntax/config inspection only; ORION was not launched and automated/manual tests were not run.


## 2026-11-21 — OpenJarvis bridge, voice flow, and Obsidian transcripts (pending manual validation)

- Installed OpenJarvis from the official source in an isolated workspace on D:, including desktop and speech extras; placed configuration, runtime data, and caches on D:. Added a loopback-only server launcher.
- Added an optional OpenJarvis SSE chat/tool-call backend and example ORION config. The current Ollama config remains the default.
- Reworked microphone capture around voice activity and short silence cutoff; added background sentence-by-sentence Piper synthesis during response streaming.
- Appended new conversation turns to daily notes in the existing Obsidian vault. Legacy `memory.json` remains intact as the rolling context cache.
- Added exact Spotify search phrase handling. It opens a Spotify URI search and asks the user to choose a result; it does not claim playback began.
- Static implementation only: no microphone, Spotify, Obsidian UI, OpenJarvis server, local inference model, or end-to-end conversation was runtime-verified. See `voice/VOICE_TESTE_MANUALE.md`.

## 2026-11-21 — Initialize Obsidian memory vault

- Created the configured empty vault at `D:\ORION\date_utilizator\ORION_Obsidian_Memory` with an `ORION-Memory-README.md` note explaining its use.
- No conversation history or personal data was moved into the vault.

## 2026-11-21 — V0.5 Core Foundation documentation

- Added `Documentatie/ORION_V0.5_Core_Foundation.md` describing the ORION-owned architecture, OpenJarvis mapping, AI backend, tools and permissions, Obsidian memory, voice interaction, usage, and pending validation.
- Documentation-only change; ORION was not started and automated tests were not run.

## 2026-11-21 — Diagnostic backend errors and resilient voice command dispatch

- Backend HTTP rejection details are now preserved and shown in the user-facing response instead of the generic communication error.
- Voice command normalization ignores common punctuation and recognizes the transcription variants `mold tastatura` and `moldul tastatura`.
- Validation: code was inspected statically; ORION and the local Ollama endpoint were not run from this session, and automated tests were not run.
## 2026-11-21 — Aliniere V0.5 la primitivele OpenJarvis și extindere input vocal

- Confirmată separarea nativă ORION inspirată de OpenJarvis: backend AI, agent, unelte și memorie au interfețe distincte; OpenJarvis nu este dependență runtime.
- Cererile AI caută acum note relevante în vault-ul Markdown configurat și le includ ca context neautoritativ. Doar informațiile salvate explicit intră în memoria pe termen lung; istoricul JSON existent rămâne neschimbat.
- Înregistrarea vocală implicită a crescut de la 5 la 30 de secunde, cu validare pentru intervalul 1–120 secunde și fără pachete noi.
- App Control, File Control, confirmările existente, modelul Ollama și streaming-ul rămân pe fluxurile actuale.
- Validare: ORION nu a fost pornit; nu s-au rulat teste automate sau verificări runtime.

Records completed work. Plans belong in `ROADMAP.md`.

## 2026-11-20 — V0.5 Core Foundation implementation

- Added ORION-owned `AIBackend`/`OllamaBackend` contracts and `config/ai.json`. The existing streaming `ask_ai` signature remains available to the terminal and Web Search summary path; Ollama model/host/options are configurable without adding packages.
- Added a structured tool registry and guarded executor. Default tools adapt the existing calculator, project state, weather, Web Search, App Control and File Control functions; replace/delete remain on their existing exact-confirmation path.
- Added a fail-closed permission manager. Read-only tools are allowlisted; agent-initiated app/file writes require a fresh one-time terminal approval; arbitrary shell and Python tools are not provided and are explicitly denied.
- Added a sequential, five-turn ORION agent loop. It consumes Ollama structured tool calls when the configured model returns them and continues normal streamed text otherwise; no model was downloaded or changed.
- Added JSON conversation-memory and Obsidian-compatible Markdown memory interfaces. Only explicitly saved `memoreaza key = value` facts are written to the configured D: vault; conversation history/profile JSON remain in place.
- Preserved App Control and File Control modules and their existing direct command paths. No OpenJarvis package, plugin, or new Python dependency was added.
- Validation status: source-only implementation; ORION was not launched, automated tests were not run, no live Ollama/Obsidian/Windows behavior was checked, and no migration was performed.

## 2026-10-22 — V0.4.2 File Control mutation support

- Extended `core/file_control.py` with new file/folder creation, UTF-8 text append, confirmed text replacement, copy, move, rename, and confirmed deletion. Existing listing, filename search, and text reading remain available.
- Added configurable recursion limits, 120-second single-use confirmation records, fresh snapshots before authorized replacement/deletion, and protected repository paths. Existing destinations are rejected for create/copy/move/rename.
- Normal deletion requests the Windows Recycle Bin. Failure does not fall back to permanent deletion. Permanent deletion requires `allow_permanent_delete: true` and its own exact confirmation; the setting remains false in the checked-in config.
- Added executor-level confirmation routing. Short acknowledgements do not authorize; `nu`, `anulează`, `renunță`, or `refuz` cancel pending confirmations.
- Added automated API and command coverage for files and folders, changes after preview, expiration, replay, recursive limits, partial copy cleanup, conflicts, path restrictions, and App Control/Web Search/weather compatibility.
- Full unittest suite: 70 passed out of 71 discovered, 1 symlink-creation test skipped because the environment disallowed creating symlinks. Reparse-point checks use simulated Windows reparse points. Provider tests are mocked.
- Added `Documentatie/FILE_CONTROL_TESTE_MANUALE.md` with tested phrases, PowerShell startup/test commands, expected responses, and the confirmation sequence. Manual Windows Recycle Bin and voice-confirmation behavior has not been exercised.
- No dependencies were installed and no commit was created.

## 2026-10-22 — V0.4.2 File Control initial read-only base

- Added `core/file_control.py` for directory listing, recursive filename/folder-name search, and UTF-8 text reading capped at 1 MB.
- Added `config/file_access.json` with support for multiple absolute allowed directories and the initial root `D:\ORION\date_utilizator`. The directory was created explicitly for this configuration.
- Access is deny-by-default. Resolved paths must remain within an allowed root; `..` escapes and symbolic-link/reparse-point paths are refused. Search does not descend into reparse points.
- Added Romanian command dispatch through the existing `core/commands.py`; App Control, Web Search, and weather routes remain covered by integration tests.
- Added `tests/test_file_control.py` and `tests/test_commands_file_control.py`. The full unittest suite ran: 47 passed out of 48 discovered, 1 skipped because symlink creation was unavailable. Reparse-point rejection used a simulated reparse point; provider compatibility tests were mocked.
- No create, modify, copy, move, rename, overwrite, or delete operation was added. No commit was created.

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
