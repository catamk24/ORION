# ORION decisions

Record accepted project choices here. Keep proposals in the context or roadmap until accepted.

## D-001 — No fixed final objective

- **Status:** Accepted
- **Decision:** Develop toward a long-term vision without a mandatory final capability or deadline.
- **Rationale:** Intermediate progress remains valuable, and future technology may change what is practical.
- **Effect:** Keep the roadmap adaptable and treat useful intermediate releases as successes.

## D-002 — Evolve through modular components

- **Status:** Accepted direction; implementation choices remain feature-driven
- **Decision:** Preserve separable components and evolve them incrementally. Tooling, routing, and agents are directions to consider, not assumed existing systems.
- **Rationale:** Components should be replaceable or extendable without unnecessary rewrites.
- **Effect:** Follow the current structure and add abstractions when a concrete need arises.

## D-003 — Web Search is a project capability

- **Status:** Implemented; runtime behavior not yet verified
- **Decision:** V0.3.1 adds explicit web search using DuckDuckGo's public HTML results page through the already-used `requests` library. It needs no paid API or new Python package.
- **Rationale:** This provides a zero-cost, no-key starting point that fits the current dependencies.
- **Tradeoff:** It depends on a third-party HTML page rather than a stable official search API. The provider can throttle or change its page, so errors are handled and provider parsing may need maintenance.
- **Effect:** Search results are displayed with their source links; validate the integration against live results before relying on it.

## D-004 — File Control is confined to configured roots

- **Status:** Accepted and implemented
- **Decision:** File Control uses an explicit list of absolute authorized roots, initially only `D:\ORION\date_utilizator`. It rejects traversal and reparse points and blocks mutation of the ORION repository outside that data directory.
- **Rationale:** The capability can expand to user-approved locations without granting whole-disk access or exposing project code to assistant commands.
- **Tradeoff:** Relative paths that resolve in multiple allowed roots are rejected as ambiguous. Directories must exist before becoming usable roots.
- **Effect:** Each source and destination is validated separately; no operation falls back to shell execution.

## D-005 — Reuse the existing command dispatcher

- **Status:** Accepted and implemented
- **Decision:** Integrate File Control into `core/commands.py`; do not introduce a separate Tool Router in V0.4.2.
- **Rationale:** Static inspection confirmed `process_command` is the existing dispatcher for App Control, Web Search, and weather.
- **Effect:** Keep file operations in `core/file_control.py` and preserve the established command dispatch boundary.

## D-006 — Mutations require bounded, explicit authorization

- **Status:** Accepted and implemented
- **Decision:** New files/directories and append, copy, move, and rename are allowed only under configured roots and never replace existing destinations. Replacing existing text and all deletion require an executor-validated phrase bound to the exact target, a one-use random code, a 120-second default expiry, and a fresh target snapshot.
- **Rationale:** The user requested file administration while retaining direct control over overwrites and deletion.
- **Tradeoff:** Confirmation state exists only in the running process and is lost on restart. The Windows Recycle Bin path is used for normal deletion; if it fails, deletion is blocked. Permanent deletion has a separate stronger phrase and is disabled unless explicitly enabled in config.
- **Effect:** “Da”, “okay”, “bine”, and other short responses cannot authorize a pending operation; explicit refusal or cancellation clears pending authorizations.

## D-007 — ORION owns its cognitive and security architecture

- **Status:** Accepted; V0.5 implementation pending validation
- **Decision:** ORION owns identity, decision logic, tool registry, permission policy, memory interfaces, and orchestration. OpenJarvis may later provide an optional adapter or infrastructure component, but it is not ORION's core and is not a required dependency.
- **Rationale:** Preserve ORION's independent evolution and avoid coupling user data or authorization to an external framework.
- **Effect:** Provider/tool/agent interfaces belong to ORION. Existing App Control and File Control remain in place.

## D-008 — Keep the existing Ollama chat contract at the application boundary

- **Status:** Accepted; V0.5 implementation pending validation
- **Decision:** Keep the public `ask_ai(user_input, memory=None, profile=None)` generator behavior and move HTTP/NDJSON details behind `AIBackend` and `OllamaBackend`. Configure Ollama and model selection in `config/ai.json`.
- **Rationale:** Preserve terminal, web-summary, and voice callers while making provider replacement an adapter concern.
- **Tradeoff:** The initial configured provider remains Ollama. A later asynchronous provider such as OpenJarvis's engine API will need a dedicated bridge; it must not leak into `main.py` or the dispatcher.
- **Effect:** No package was added and the existing model/configuration remains the default.

## D-009 — Agent tools are allowlisted and approval-gated

- **Status:** Accepted; V0.5 implementation pending validation
- **Decision:** Agent actions run through ORION's schema registry, argument validation, permission policy, and executor. Read-only tools can run automatically when explicitly listed. Side effects require one-time approval. Shell and arbitrary Python execution are always denied. Tool calls run sequentially.
- **Rationale:** A model request is not authorization, and parallel execution complicates review and file safety.
- **Effect:** App Control still uses its local registry; File Control still enforces its configured roots and exact confirmation paths. Replace/delete are not exposed as autonomous tools.

## D-010 — Use Obsidian-compatible Markdown for explicitly saved long-term facts

- **Status:** Accepted; V0.5 implementation pending validation
- **Decision:** Keep conversation history in the existing `memory.json` format and mirror only facts explicitly saved with `memoreaza key = value` into Markdown under `D:\ORION\date_utilizator\ORION_Obsidian_Memory`.
- **Rationale:** Obsidian is already installed on D:, Markdown is portable, and explicit saving avoids automatic retention of unconfirmed conversation content.
- **Tradeoff:** Initial retrieval is bounded keyword search, not semantic/vector search. The dedicated vault folder is created on first saved fact; the installed Obsidian application folder is not used as a vault.
- **Effect:** Existing profile and conversation persistence remain compatible; no migration or model-derived auto-memory is performed.

## D-011 — Adaptăm primitivele OpenJarvis în arhitectura ORION

- **Status:** Acceptat; fundație V0.5 în curs de validare
- **Decizie:** ORION folosește ca reper separarea dintre Engine, Agent, Tools și Memory din OpenJarvis, implementate în module ORION. Identitatea, politica de permisiuni, memoria și orchestrarea rămân controlate de ORION. Nu se adaugă OpenJarvis ca dependență runtime.
- **Rationale:** Păstrăm avantajul unei arhitecturi modulare fără a transfera nucleul cognitiv sau datele utilizatorului către un framework extern.
- **Efect:** Ollama rămâne în spatele `AIBackend`; `AgentOrchestrator`, `ToolExecutor` și `ObsidianMarkdownMemory` comunică prin interfețele ORION. Notele Obsidian salvate explicit pot fi recuperate în context. Primitivele Learning/traces sunt amânate până când există o cerință concretă.

## D-012 — OpenJarvis opțional și Obsidian ca memorie durabilă

- **Status:** Acceptat; implementare în așteptarea validării manuale (2026-11-21)
- **Decizie:** Instalăm upstream OpenJarvis izolat pe D: și îl conectăm prin adaptorul provider ORION. Configurația Ollama existentă rămâne implicită până când un serviciu local de inferență și un model sunt confirmate. Transcripturile viitoare și faptele salvate explicit se scriu în vault-ul Obsidian dedicat de pe D:; `memory.json` rămâne cache-ul compatibil de context.
- **Rațiune:** ORION își păstrează identitatea și executarea uneltelor cu protecțiile existente. Markdown-ul rămâne lizibil și controlat local.
- **Compromis:** Transcripturile sunt plaintext; căutarea este lexicală, cu limite. Bridge-ul OpenJarvis nu poate răspunde până nu există motorul local. Latența capturii/transcrierii/TTS nu a fost măsurată.


## D-013 - Obsidian is the primary permanent memory

- **Status:** Accepted and implemented in V0.6; runtime validation pending.
- **Decision:** Store all new user and ORION conversation messages in categorized daily Markdown notes. Store explicit facts under `Memories/` and the structured profile in `Personal/Profile.md`. Load recent context and search from the vault.
- **Migration:** On first vault initialization, import legacy `memory.json` messages and `profile.json` once. Keep the originals untouched as backups; after a vault marker is written, the application no longer reads or writes either file.
- **Tradeoff:** Automatic categories use simple keyword rules and can be corrected by moving notes in Obsidian. Search is lexical and bounded, not semantic.
- **Effect:** Obsidian is the sole ongoing conversation/profile memory store; no Obsidian plugin or API is required.

- **Superseded in V0.6:** the optional ORION OpenJarvis adapter/configuration and JSON-backed conversation/profile persistence were removed from the active application. The external isolated OpenJarvis install is unchanged.

## D-014 — Dezactivarea implicită a uneltelor agentului pentru modelul curent

- **Status:** Acceptat și implementat (2026-12-04).
- **Decizie:** agent_tools_enabled este false în configurația implicită. ORION trimite conversațiile normale către ask_ai fără scheme de unelte; uneltele agentului se activează doar explicit, după configurarea unui model compatibil.
- **Rațiune:** Ollama a răspuns HTTP 400 la cererile cu schemele ORION și a raportat că gemma3:4b nu suportă tools; conversația simplă fără unelte a răspuns HTTP 200.
- **Compromis:** Conversația implicită nu poate solicita autonom unelte. Comenzile locale deterministe rămân rutate de dispatcher, iar funcțiile agentului și aprobările sunt păstrate pentru un model compatibil.
- **Efect:** Conversația standard cu Gemma funcționează fără schema de tool calling; noul model și ruta agentului trebuie validate înainte de activare.
