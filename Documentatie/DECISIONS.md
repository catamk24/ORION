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
