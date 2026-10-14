# ORION development instructions

Before changing the implementation, read `Documentatie/ORION_CONTEXT.md`, `Documentatie/ROADMAP.md`, `Documentatie/DECISIONS.md`, and the latest entries in `Documentatie/CHANGELOG.md`.

- Preserve the existing modular structure and follow its established patterns.
- Avoid rewriting working systems without a concrete need.
- Keep tool execution, routing, and agent capabilities separable as they evolve.
- Distinguish verified implementation state from plans, reported historical test results, and long-term vision.
- Do not implement roadmap items unless the user explicitly asks for that work.
- Explain significant architectural tradeoffs and record accepted decisions in `Documentatie/DECISIONS.md`.
- Update the changelog only for work actually completed; do not describe static inspection as a runtime test.

Current baseline: V0.3.1 Web Search has been implemented as a separate module, but live search behavior has not yet been validated in the project environment. No next feature is selected. ORION has no fixed final milestone.
