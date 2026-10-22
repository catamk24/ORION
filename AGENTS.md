# ORION development instructions

Before changing the implementation, read `Documentatie/ORION_CONTEXT.md`, `Documentatie/ROADMAP.md`, `Documentatie/DECISIONS.md`, and the latest entries in `Documentatie/CHANGELOG.md`.

- Preserve the existing modular structure and follow its established patterns.
- Avoid rewriting working systems without a concrete need.
- Keep tool execution, routing, and agent capabilities separable as they evolve.
- Distinguish verified implementation state from plans, reported historical test results, and long-term vision.
- Do not implement roadmap items unless the user explicitly asks for that work.
- Explain significant architectural tradeoffs and record accepted decisions in `Documentatie/DECISIONS.md`.
- Update the changelog only for work actually completed; do not describe static inspection as a runtime test.
- After implementing a user-facing capability, document the Romanian command phrases that the dispatcher actually recognizes, give copyable examples and expected results, and provide exact manual test instructions. Verify each documented phrase in code and, where practical, in automated tests. Clearly mark config-gated, unverified, and future behavior.

Current baseline (2026-10-22): V0.4.2 File Control supports read-only discovery and text reading plus configured file and directory creation, append, confirmed replacement, copy, move, rename, and confirmed deletion. Permanent deletion is disabled by default. `core/commands.py` is the existing dispatcher; there is no separate Tool Router. The full automated suite passes with one symlink-creation test skipped because the environment disallowed it. Windows Recycle Bin behavior and voice recognition of exact confirmation phrases still need manual validation. ORION has no fixed final milestone.
