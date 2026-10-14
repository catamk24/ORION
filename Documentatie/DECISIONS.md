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
